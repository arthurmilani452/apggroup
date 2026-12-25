"""O BANCO COFRÃO por fora e a zona 6 (Centro Financeiro). Só visual: a colisão fica nas caixas do builder.

O Banco é desenhado no frame do prédio: a origem no meio da porta da frente, na soleira (y = 0 é o piso do saguão), a frente é -Z. A praça fica
em PRACA_Y (-1,2): três degraus de 0,4 descem da porta até ela. O saguão (CofraoDentro.py) começa em z = 1,6, atrás da parede da frente.
No mapa ele fica no canto do fim da zona, virado 45 graus: a calçada passa na linha -0,707 x - 0,707 z = BOCA, e quem passa vê a quina e o lado de -X.
  CofraoPredio      a casca: paredes de pedra de cantos redondos, quatro colunas de moedas empilhadas (uma moeda torta em cada), o aro de cofre
                    da porta, o frontão redondo do nome, o tambor de vidro azul e a moeda gigante onde o porco pisa. Em volta, janelas e pilastras no
                    mesmo ritmo, e uma graça em cada lado: o porquinho entalado na janela (-X, o da rua), o varal de notas (+X) e a porta dos
                    ratos (fundo). Sem o interior
  CofraoPorco       o porco-cofrinho mascarado (a Pivot no pé dele). Mexem: Moeda (desliza na fenda), Orelhas e Olhos (giram no eixo X)
  CofraoNome        BANCO COFRÃO / PIGGY BANK em letras 3D no frontão, uma malha por idioma (Letras3D.py)
  CofraoPraca       a praça redonda com a moeda do focinho no piso e a boca aberta para a calçada, entre duas pilhas de moedas com um globo de luz
A rua (a Pivot no chão, no meio de cada um; a frente em -Z):
  ArcoFinanceiro    a entrada da zona, irmã das do Entradas.py (a cara para -X): pilhas de moedas, o painel da bolsa, o pombo executivo (Cabeca mexe)
                    e, nas costas, o extrato com o lugar da frase (ARCO_FRASES)
  PosteFinanceiro   o poste com o rabo do porco, a lâmpada para a pista (-Z)
  VasoFinanceiro    a árvore podada em bola que dá moeda
  TorreFinanceira1  a torre de camisa e gravata, a de vidro azul (55 de alto)
  TorreFinanceira2  a pilha de moedas de vidro verde, a mais alta (68)
  TorreFinanceira3  a Bolsa, baixa e larga (46 x 37): o telão dos números e a campainha de balcão no telhado
  TorreFinanceira4  o prédio-calculadora, com a bobina de papel saindo do alto (49)
O que acende de noite (NightGlow): Lampada no prédio, na praça e no arco, Nome<idioma> no nome e no arco (a grossura é do Contorno<idioma>), Janela nas torres (as salas, o
telão e o visor: a regra das janelas da rua, swap.NIGHT_WINDOWS) e Bulb no poste.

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
# a pedra é creme, e não branca: no sol do jogo (Brightness 3) a clara do contrato estourava. O piso da praça fica um tom abaixo da parede
PEDRA, PEDRA2, PEDRA3 = (230, 211, 176), (202, 179, 142), (176, 157, 127)
VIDRO, VIDRO2, REFLEXO = (96, 170, 235), (58, 122, 200), (190, 228, 252)
ACO, ACO2 = (176, 186, 200), (92, 102, 120)
OURO, OURO2, OURO3 = (255, 196, 64), (236, 160, 40), (255, 216, 96)
ROSA, ROSA2, ROSA3 = (255, 150, 170), (238, 106, 138), (255, 208, 218)
MARINHO, NOTA, NOTA2, NOTA3 = (26, 40, 82), (88, 176, 104), (52, 128, 76), (206, 238, 200)
PISO, PISO2 = (204, 184, 150), (180, 157, 121)
CREME, TINTA, FITA, TAPETE = (255, 246, 220), (58, 26, 52), (206, 212, 222), (198, 44, 66)
ACESA = (255, 226, 150)  # o que acende de noite (Lampada, Janela nas torres): o jogo acende na própria cor, e o creme quase branco virava um borrão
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


def shape_parede(bm, pontos, z0, z1, emendas):
    """Um pedaço de parede em pé, de z0 a z1. Nas `emendas` (os x em que ele encosta no pedaço vizinho) fica sem a tampa: ninguém a vê, e ela riscava a
    linha da emenda."""
    a, b = [[bm.verts.new((x, y, z)) for x, y in pontos] for z in (z0, z1)]
    face(bm, a, (0, 0, -1))
    face(bm, b, (0, 0, 1))
    pares = list(zip(pontos, pontos[1:] + pontos[:1]))
    gira = 1 if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in pares) > 0 else -1
    for k, ((x0, y0), (x1, y1)) in enumerate(pares):
        k2 = (k + 1) % len(pares)
        if not any(abs(x0 - x) < 1e-6 and abs(x1 - x) < 1e-6 for x in emendas):
            face(bm, [a[k], a[k2], b[k2], b[k]], (gira * (y1 - y0), gira * (x0 - x1), 0))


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
DEITA = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))  # (x, profundidade, y) -> (x, y, -profundidade): moldura de janela


# ------------------------------------------------------------------------------------------------- o prédio
FUNDO, LADO, RAIO_FRENTE, RAIO_FUNDO = 66.0, 42.0, 13.0, 18.0
COLUNAS = (-25.8, -14.2, 14.2, 25.8)
COLUNA_Z, MOEDAS = -4.6, 10
PORTA_C, PORTA_R, PORTA_U = 6.05, 9.35, 7.15  # o círculo da porta (altura do centro e raio) e a meia largura do vão
SAGUAO_X, SAGUAO_Y, SAGUAO_Z = 26.0, 20.0, 1.6  # onde o CofraoDentro.py começa: a cara de dentro da parede da frente é este plano
JANELA_X, JANELA_U, JANELA_Y0, JANELA_Y1 = 20.0, 3.4, 2.2, 15.2
RETO, CURVA = FUNDO - RAIO_FRENTE - RAIO_FUNDO, RAIO_FUNDO * math.pi / 2  # o lado reto e a quina do fundo, medidos pela parede
MEIA_VOLTA = RETO + CURVA + LADO - RAIO_FUNDO  # do começo do lado reto até o meio do fundo
JANELA_S = -5.1  # as janelas dos lados: a primeira na quina da frente, sete de cada lado no mesmo passo e a do meio do fundo
JANELA_P = (MEIA_VOLTA - JANELA_S) / 7
PORTICO = dict(x=30.4, z=-8.0, y0=17.6, y1=20.1)
FRONTAO = dict(meia=28.5, sobe=13.4, z=-6.9, fundo=12.0)
TAMBOR = dict(z=26.0, a=30.0, b=24.5, y0=21.3, y1=37.2)
TUBO = (33.0, 8.0)  # a boca do tubo; do outro lado, na mesma altura, a moeda com o focinho


def coluna(m, x, torta):
    z = COLUNA_Z
    m.lathe("Pedra", PEDRA, [(3.2, PRACA_Y - .1), (3.2, .3), (3.0, .52), (2.9, .84), (2.7, 1.0)], (x, 0, z), segments=16)
    y0, h = .95, 15.8 / MOEDAS
    miolo = [(x + 2.26 * a, z + 2.26 * b, a, b) for a, b in arco(0, 0, 1, 0, 330, 11)]
    poe(m, "MoedaC", OURO2, shape_faixa, linha=miolo, perfil=[(0, y0), (0, y0 + 15.8)])  # fecha a fresta entre as moedas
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


def janela(m, lugar, u, y0, y1, vidro=True, fundo=.42, pe=0.0, cruz=None):
    """Uma janela aplicada na parede (o plano XY de `lugar`, de frente para -Z): a moldura redonda, a cruz e, se tiver vidro, a folha azul com o
    reflexo desenhado e a bandeira âmbar em cima, que de noite acende.
    pe: quanto a moldura entra na parede (na quina redonda a parede foge das beiradas). cruz: a altura em que a cruz começa."""
    linha = vao(u, y0, y1, 8)
    poe(m, "Aro", OURO, shape_faixa, lugar @ DEITA, linha=linha, perfil=[(.72, -pe), (.72, .62), (.46, .9), (.0, .84), (0, fundo)])
    for q, a, b in (("v", cruz or y0, y1 - .02), ("h", -u, u)):  # a cruz da janela
        c = [(-.16, a), (.16, a), (.16, b), (-.16, b)] if q == "v" else [(a, y1 - u - .16), (b, y1 - u - .16), (b, y1 - u + .16), (a, y1 - u + .16)]
        poe(m, "Aro", OURO, shape_poligono, lugar, pontos=c, z=-fundo - (.14 if q == "v" else .1))
    if vidro:
        folha(m, lugar, u, y0, y1, fundo)
        for du, w in ((-.62, .5), (.12, .22)):
            k = 2.2
            poe(m, "Reflexo", REFLEXO, shape_poligono, lugar, z=-fundo - .06,
                pontos=[(u * du - w, y0 + 1.2), (u * du + w, y0 + 1.2), (u * du + w + k, y1 - u - .8), (u * du - w + k, y1 - u - .8)])


def folha(m, lugar, u, y0, y1, fundo):
    poe(m, "Vidraca", VIDRO2, shape_poligono, lugar, pontos=[(-u, y0), (u, y0), (u, y1 - u), (-u, y1 - u)], z=-fundo)
    poe(m, "Lampada", ACESA, shape_poligono, lugar, pontos=arco(0, y1 - u, u, 0, 180, 8), z=-fundo)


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
    # a parede da frente (z de 0 a SAGUAO_Z), com o vão da porta e as duas janelas: cada lado em dois pedaços, com a emenda no meio da janela
    topo = arco(0, PORTA_C, PORTA_R + .6, 90, 36.8, 6)  # maior que o vão: a emenda fica atrás da cinta de aço
    j, u, a0, a1 = JANELA_X, JANELA_U, JANELA_Y0, JANELA_Y1
    alto = SAGUAO_Y + .4  # passa do forro do saguão: nenhuma fresta em cima
    lado_a = [(PORTA_U + .8, PRACA_Y), (j, PRACA_Y), (j, a0), (j - u, a0)] + arco(j, a1 - u, u, 180, 90, 5) + [(j, alto), (0, alto)] + topo
    lado_b = [(j, PRACA_Y), (29.2, PRACA_Y), (29.2, alto), (j, alto)] + arco(j, a1 - u, u, 90, 0, 5) + [(j + u, a0), (j, a0)]
    for s in (-1, 1):
        for q in (lado_a, lado_b):
            poe(m, "Pedra", PEDRA, shape_parede, pontos=[(s * x, y) for x, y in q], z0=0, z1=SAGUAO_Z, emendas=(0, s * j))
        lugar = lp.place((s * j, 0, 0))
        janela(m, lugar, u, a0, a1, vidro=False, fundo=.05)
        # o vidro translúcido, com as duas caras (de dentro também se vê a rua)
        for z, fora in ((.55, -1), (.75, 1)):
            poe(m, "Vidro", VIDRO, shape_poligono, lugar, "Glass", pontos=[(x, y) for x, y, _, _ in vao(u, a0, a1, 8)], z=z, fora=fora)
        # a moldura de dentro, .06 para dentro do vão: no plano da pedra ela cintilaria
        poe(m, "Aro", OURO, shape_faixa, lp.place((s * j, 0, SAGUAO_Z), (0, 180, 0)) @ DEITA, linha=vao(u, a0, a1, 8),
            perfil=[(.6, 0), (.45, .3), (-.06, .3), (-.06, -.85)])
    # a volta inteira no mesmo ritmo: janela, pilastra, janela...
    for lado in (-1, 1):
        for k in range(7):
            aqui, entre = na_parede(JANELA_S + JANELA_P * k, lado, .1), na_parede(JANELA_S + JANELA_P * (k + .5), lado)
            if lado < 0 and k == 0:
                entalado(m, aqui)
            else:
                janela(m, aqui, u, a0, a1, pe=.6)
            pilastra(m, entre)
    fundo = na_parede(MEIA_VOLTA, 1, .1)
    janela(m, fundo, u, a0, a1)
    varal(m)
    porta_dos_ratos(m, na_parede(MEIA_VOLTA, 1))


def na_parede(s, lado, fora=0.0):
    """O lugar na parede a s studs do começo do lado reto (z = 13), andando para o fundo; s negativo entra na quina da frente. O plano XY da matriz
    fica de frente para fora (-Z), a `fora` studs da parede."""
    if s < 0:
        a = s / RAIO_FRENTE
        n, x, z = (math.cos(a), math.sin(a)), LADO - RAIO_FRENTE * (1 - math.cos(a)), RAIO_FRENTE * (1 + math.sin(a))
    elif s <= RETO:
        n, x, z = (1.0, 0.0), LADO, RAIO_FRENTE + s
    elif s <= RETO + CURVA:
        a = (s - RETO) / RAIO_FUNDO
        n, x, z = (math.cos(a), math.sin(a)), LADO - RAIO_FUNDO * (1 - math.cos(a)), FUNDO - RAIO_FUNDO * (1 - math.sin(a))
    else:
        n, x, z = (0.0, 1.0), LADO - RAIO_FUNDO - (s - RETO - CURVA), FUNDO
    return lp.place((lado * x, 0, z), (0, math.degrees(math.atan2(-lado * n[0], -n[1])), 0)) @ lp.place((0, 0, -fora))


def pilastra(m, lugar):
    """A pilastra entre duas janelas, do chão à cornija, com a marca do banco (a moeda com o focinho) no alto."""
    plano = [(1.0, 0, 1, 0), (.68, -.92, .45, -.9), (-.68, -.92, -.45, -.9), (-1.0, 0, -1, 0)]
    poe(m, "Pedra", PEDRA, shape_faixa, lugar, linha=plano, fechada=False,
        perfil=[(.3, PRACA_Y - .1), (.3, 1.9), (0, 2.3), (0, 17.4), (.1, 17.7), (.1, 19.7)])
    cara = lugar @ lp.place((0, 15.4, 0))
    borda = elipse(0, 0, 1.4, 1.4, 11)
    poe(m, "Aro", OURO, shape_faixa, cara @ DE_PE, linha=borda, perfil=[(0, .5), (0, 1.12), (-.22, 1.3)])
    poe(m, "Aro", OURO, shape_tampa, cara @ DE_PE, linha=borda, d=-.22, y=1.3)
    poe(m, "MoedaB", OURO2, shape_poligono, cara, pontos=oval(0, 0, .84, .64, 9), z=-1.33)
    for x in (-.31, .31):
        poe(m, "Escuro", TINTA, shape_poligono, cara, pontos=oval(x, 0, .15, .25, 5), z=-1.36)


def entalado(m, lugar):
    """O ladrão que não coube: a vidraça desceu nas costas do porquinho e ficaram para fora o traseiro, o rabo e as duas patas no ar."""
    u, y0, y1, corte = JANELA_U, JANELA_Y0, JANELA_Y1, 8.3
    janela(m, lugar, u, y0, y1, vidro=False, pe=.6, cruz=corte)
    folha(m, lugar, u, corte, y1, .42)
    poe(m, "Escuro", TINTA, shape_poligono, lugar, pontos=[(-u, y0), (u, y0), (u, corte), (-u, corte)], z=-.42)
    m.add("Aro", OURO, lp.shape_box, lugar @ lp.place((0, corte, -.8)), size=(2 * u, .8, .8), bevel=0)
    m.add("Porquinho", ROSA, lp.shape_dome, lugar @ lp.place((0, 5.15, -.35), (-90, 0, 0), (1, 1, .93)), radius=3.25, height=2.9, segments=16, rings=5)
    for lado, y, z in ((-1, 3.5, -5.2), (1, 2.5, -4.9)):  # uma pata mais alta que a outra: ele está esperneando
        pe = Vector((lado * 1.95, y, z))
        m.add("Porquinho", ROSA, lp.shape_tube, lugar, points=[(lado * 1.4, 3.9, -1.9), (lado * 1.75, 3.4, -3.4), tuple(pe)], radius=[1.15, .95, .85], segments=8, cap_rings=1)
        m.add("Casco", ROSA2, lp.shape_tube, lugar, points=[tuple(pe + Vector((0, -.02, -.1))), tuple(pe + Vector((lado * .1, -.12, -.62)))], radius=[.95, .9], segments=8, cap_rings=1)
    eixo, lado_, cima_ = Vector((.5, .72, -.48)), Vector((.82, -.57, 0)), Vector((-.27, -.39, -.88))  # o rabo é uma mola que sobe torta
    rabo = [Vector((-.1, 6.7, -2.55))] + [Vector((0, 7.2, -3.2)) + eixo * .145 * k + (lado_ * math.cos(math.radians(44 * k)) + cima_ * math.sin(math.radians(44 * k))) * .56 for k in range(14)]
    m.add("Casco", ROSA2, lp.shape_tube, lugar, points=[tuple(q) for q in rabo], radius=[.34] + [.32 - .01 * k for k in range(14)], segments=5, cap_rings=1)


def varal(m):
    """Dinheiro lavado seca no varal: três notas e a cueca de bolinhas do gerente, na frente da janela da quina de +X."""
    y, pontas = 14.9, (-10.4, 1.5)
    a, b = [na_parede(s, 1) @ Vector((0, y, -3.2)) for s in pontas]
    for s, p in zip(pontas, (a, b)):
        q = na_parede(s, 1)
        m.sweep("Aro", OURO, [q @ Vector((0, y - 1.5, -.3)), q @ Vector((0, y - .5, -1.7)), p + Vector((0, .12, 0))], .2, segments=5)
    d = (b - a).normalized()
    fora = Vector((d.z, 0, -d.x))
    fora = fora if fora.dot(a - Vector((0, a.y, 33))) > 0 else -fora
    giro = math.degrees(math.atan2(-fora.x, -fora.z))

    def corda(t):
        return a.lerp(b, t) + Vector((0, -3.4 * t * (1 - t), 0))

    m.sweep("Corda", CREME, [corda(k / 7) for k in range(8)], .11, segments=3)
    for t, cai, larg in ((.14, 5, 2.7), (.38, -3, 2.7), (.62, 2, 2.2), (.86, -5, 2.7)):
        q = lp.place(corda(t), (0, giro, cai))
        for k in (-1, 1):  # os prendedores, um de cada lado da corda
            for lado in (-1, 1):
                poe(m, "Tapete", TAPETE, shape_poligono, q, pontos=quadro(k * larg * .36, -.02, .3, .62), z=.13 * lado, fora=lado)
        if larg > 2.5:
            for fora_, cor, rot in ((-1, NOTA, "Nota"), (1, NOTA, "Nota")):
                poe(m, rot, cor, shape_poligono, q, pontos=quadro(0, -.85, larg, 1.6), z=.03 * fora_, fora=fora_)
            poe(m, "Nota2", NOTA3, shape_poligono, q, pontos=quadro(0, -.85, larg - .45, 1.15), z=-.06)
            poe(m, "Nota3", NOTA2, shape_poligono, q, pontos=oval(0, -.85, .5, .42, 8), z=-.09)
        else:
            cueca = [(-1.1, 0), (1.1, 0), (1.4, -2.0), (.22, -2.0), (0, -1.15), (-.22, -2.0), (-1.4, -2.0)]
            for fora_ in (-1, 1):
                poe(m, "Branco", (255, 255, 255), shape_poligono, q, pontos=cueca, z=.03 * fora_, fora=fora_)
            poe(m, "Tapete", TAPETE, shape_poligono, q, pontos=[(-1.12, 0), (1.12, 0), (1.16, -.32), (-1.16, -.32)], z=-.06)
            for x, v in ((-.75, -.75), (.72, -.8), (-.85, -1.55), (.86, -1.5), (0, -.72)):
                poe(m, "Porquinho", ROSA2, shape_poligono, q, pontos=oval(x, v, .2, .2, 6), z=-.06)


def porta_dos_ratos(m, lugar):
    """No rodapé do fundo, a porta da frente em miniatura: tapete, duas pilhas de moedinhas e dois olhos no escuro."""
    y, sai = PRACA_Y, 1.0
    boca_ = [(a, b, na, 0 if b == y else nb) for a, b, na, nb in vao(.85, y, y + 2.1, 6)]
    poe(m, "Escuro", TINTA, shape_poligono, lugar, pontos=[(a, b) for a, b, _, _ in boca_], z=-sai + .1)
    poe(m, "Aro", OURO, shape_faixa, lugar @ DEITA, linha=boca_, perfil=[(.34, 0), (.34, sai), (.17, sai + .16), (0, sai), (0, sai - .1)])
    for x in (-.32, .32):
        poe(m, "Branco", (255, 255, 255), shape_poligono, lugar, pontos=oval(x, y + 1.05, .2, .26, 7), z=-sai + .06)
        poe(m, "Escuro", TINTA, shape_poligono, lugar, pontos=oval(x + .05, y + 1.02, .09, .14, 5), z=-sai + .03)
    for lado in (-1, 1):
        pilha = [q for i in range(2 if lado < 0 else 3) for q in ((.46, y - .05 + .5 * i), (.38, y + .4 + .5 * i))]
        m.add("Aro", OURO, lp.shape_lathe, lugar @ lp.place((lado * 1.75, 0, -1.15)), profile=pilha, segments=7)
    poe(m, "Tapete", TAPETE, shape_tapete, lugar, corte=[(-sai, y + .06), (-3.1, y + .06)], x0=-.6, x1=.6, fora=((0, 1, 0),))


def degraus(m):
    for k, (x, z, r) in enumerate(((29.6, -4.0, 3.0), (31.6, -8.0, 5.0), (33.6, -12.0, 7.0))):
        y = -.4 * k
        canto = volta(-x, x, z, z + 2 * r + 1, r, r, 5)
        linha = [(x, SAGUAO_Z, 1, 0)] + canto[5::-1] + canto[-1:-7:-1] + [(-x, SAGUAO_Z, -1, 0)]
        poe(m, "Pedra2", PEDRA2, shape_faixa, linha=linha, fechada=False, perfil=[(0, y - .5), (0, y - .1), (-.12, y)])
        poe(m, "Pedra", PEDRA, shape_tampa, linha=linha, d=-.12, y=y)
    # o tapete: sai da porta, desce os degraus e chama para dentro
    corte = [(SAGUAO_Z, .06), (-4.06, .06), (-4.06, -.34), (-8.06, -.34), (-8.06, -.74), (-12.06, -.74), (-12.06, -1.05), (-15.3, -1.05)]
    for nome, cor, x0, x1 in (("Tapete", TAPETE, -5.2, 5.2), ("Friso", OURO, -5.9, -5.2), ("Friso", OURO, 5.2, 5.9)):
        poe(m, nome, cor, shape_tapete, corte=corte, x0=x0, x1=x1)


def shape_tapete(bm, corte, x0, x1, fora=None):
    """Uma chapa dobrada: o corte [(z, y)...] corrido de x0 a x1. fora: o lado de cada dobra (sem ele, para cima e para a rua, como no tapete)."""
    a, b = [[bm.verts.new((x, y, z)) for z, y in corte] for x in (x0, x1)]
    for k in range(len(corte) - 1):
        (z0, y0), (z1, y1) = corte[k], corte[k + 1]
        face(bm, [a[k], b[k], b[k + 1], a[k + 1]], fora[k] if fora else (0, abs(z1 - z0), -abs(y1 - y0)))


def shape_aro(bm, perfil, a0, a1, n, meio):
    """Um pedaço de aro virado para dentro do saguão (+Z): o perfil [(raio, z)...] corrido do ângulo a0 ao a1 em volta de `meio`."""
    aneis = [[bm.verts.new((x, y, z)) for x, y in arco(*meio, r, a0, a1, n)] for r, z in perfil]
    for (r0, z0), (r1, z1), a, b in zip(perfil, perfil[1:], aneis, aneis[1:]):
        for k in range(n):
            c = (a[k].co + a[k + 1].co) / 2
            f, g = (c.x - meio[0]) / r0, (c.y - meio[1]) / r0
            face(bm, [a[k], a[k + 1], b[k + 1], b[k]], (f * (z0 - z1), g * (z0 - z1), abs(r1 - r0)))


def porta(m):
    """O aro de cofre da porta: o tubo dourado, a cinta de aço com os parafusos e as bochechas escuras até o vão."""
    a0, a1 = -36.0, 216.0
    pontos = [(x, y, -.45) for x, y in arco(0, PORTA_C, 10.95, a0, a1, 28)]
    m.sweep("Aro", OURO, pontos, .66, segments=9)
    # a cinta vai mais longe que o tubo: até embaixo do piso, para não sobrar uma fresta no pé
    fora, dentro = arco(0, PORTA_C, 10.95, -41, 221, 28), arco(0, PORTA_C, PORTA_R, -41, 221, 28)
    poe(m, "Aco", ACO, shape_cinta, a=fora, b=dentro, z=-.6, volta=.45)
    for i in range(13):
        a = math.radians(-24 + 228 * i / 12)
        m.dome("Parafuso", ACO2, .4, .3, (10.14 * math.cos(a), PORTA_C + 10.14 * math.sin(a), -.58), (-90, 0, 0), segments=6, rings=2)
    sobe = arco(0, PORTA_C, PORTA_R + .05, -40.55, 40.55, 10)  # até a beirada do vão (x = PORTA_U)
    for s in (-1, 1):
        for z, fora in ((-.2, -1), (SAGUAO_Z + .04, 1)):
            poe(m, "Aco2", ACO2, shape_poligono, pontos=[(s * x, y) for x, y in sobe], z=z, fora=fora)
    # a garganta, de fora até o saguão: aço claro com um filete de luz no meio (de noite ele desenha a porta)
    beira = [(PORTA_U, 0)] + arco(0, PORTA_C, PORTA_R, 40.1, 139.9, 10) + [(-PORTA_U, 0)]
    for rot, cor, z0, z1 in (("Aco", ACO, -.2, .4), ("Lampada", ACESA, .4, .95), ("Aco", ACO, .95, SAGUAO_Z + .04)):
        poe(m, rot, cor, shape_vao, pontos=beira, z0=z0, z1=z1, meio=(0, PORTA_C))
    # por dentro: o aro dourado, a cornija e o rodapé, na altura dos da parede do cofre, que fica de frente para esta
    z = SAGUAO_Z
    poe(m, "Aro", OURO, shape_aro, perfil=[(PORTA_R, z + .04), (PORTA_R + .15, z + .4), (10.5, z + .4), (10.9, z - .02)], a0=a0, a1=a1, n=22, meio=(0, PORTA_C))
    for rot, cor, y0, y1, f in (("Pedra", PEDRA, 18.7, SAGUAO_Y, .55), ("Aro", OURO, 18.3, 18.7, .36)):
        poe(m, rot, cor, shape_tapete, corte=[(z, y0), (z + f, y0), (z + f, y1)], x0=-SAGUAO_X, x1=SAGUAO_X, fora=((0, -1, 0), (0, 0, 1)))
    for s in (-1, 1):
        a, b = sorted((s * 10.8, s * SAGUAO_X))
        poe(m, "Pedra", PEDRA, shape_tapete, corte=[(z + .34, .0), (z + .34, .8), (z, 1.0)], x0=a, x1=b, fora=((0, 0, 1), (0, 1, .5)))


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
    x, y = TUBO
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
        poe(m, "Lampada", ACESA, shape_tampa, lp.place((x, 0, -4.4)), linha=[(a, b, 0, 0) for a, b in arco(0, 0, 1.35, 0, 330, 11)], d=0, y=y0 - .08, cima=False)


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
        m.dome("Lampada", ACESA, .5, .4, (r * math.cos(a), cy + r * math.sin(a), z - .88), (-90, 0, 0), segments=6, rings=2)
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
    m = lp.Model("CofraoPredio", 19000, view=(.45, .32, -1.0), sharp=VIVA)
    m.separate("Lampada")  # o que acende de noite: sem isso a faixa de baixo do tambor, da mesma cor, acendia junto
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
BOCA_A, BOCA = 225.0, 44.0  # a boca olha para (-X, -Z); a beira da calçada fica a 44 studs da porta, onde a volta da praça encosta nela
MARCO = (40.2, 27.85, 3.7)  # os dois marcos: a distância da porta para a calçada, o tanto para cada lado e o raio do pé. Entre eles, 48 livres
LEQUE = ((44.0, None), (33.6, 28.95), (36.0, 28.1), (38.2, 27.9))  # a beirada sai da volta a 44 graus do meio da boca e abre até o marco
BUEIRO = (-38.5, -8.0, 2.5)  # o bueiro da rua (é do jogo: builder/cofrao.py): nada desenhado em cima dele


def praca():
    """A praça redonda: a beirada morre nas paredes dos dois lados do prédio e, na calçada, abre uma boca de 48 studs no mesmo piso, sem degrau, entre
    dois marcos redondos com pilhas de moedas. A cinta serrilhada faz da praça toda uma moeda; no meio, a moeda com o focinho. O piso é chato."""
    m = lp.Model("CofraoPraca", 3000, view=(-.8, .9, -1.0), sharp=VIVA)
    m.separate("Lampada")  # os globos dos marcos: acendem de noite
    y = PRACA_Y + .03  # cada camada do desenho sobe .03, como na rua nova: o pé, que pisa na colisão (PRACA_Y), não afunda nele
    ma, mb, mr = MARCO
    fim = math.degrees(math.asin(11.9 / PRACA_R))  # quanto a volta passa de z = 0 até entrar na parede do lado

    def volta_(r, a0, a1, n):
        return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

    def rua(a, b):
        """a studs da porta para a calçada, b para o lado (+ é o lado da frente do prédio)."""
        c, s_ = math.cos(math.radians(BOCA_A)), math.sin(math.radians(BOCA_A))
        return a * c - b * s_, a * s_ + b * c

    def beirada(lado, fora, n):
        """A linha da beirada, da parede até o marco daquele lado: [(x, z, nx, nz)...], a `fora` studs para fora."""
        out = [(x, z, x / PRACA_R, z / PRACA_R) for x, z in volta_(PRACA_R, 270 + lado * (90 + fim), BOCA_A + lado * LEQUE[0][0], n)]
        pts = LEQUE[1:]
        for i, (a, b) in enumerate(pts):
            (a0, b0), (a1, b1) = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
            t = Vector((a1 - a0, b1 - b0)).normalized()
            (x, z), (nx, nz) = rua(a, lado * b), rua(-t.y, lado * t.x)
            out.append((x, z, nx, nz))
        return [(x + nx * fora, z + nz * fora, nx, nz) for x, z, nx, nz in out]

    esquerda, direita = [[(x, z) for x, z, _, _ in beirada(lado, -.8, n)] for lado, n in ((-1, 8), (1, 28))]
    borda = LEQUE[-1][1] - .8
    poe(m, "Piso", PISO, shape_chao, pontos=esquerda + [rua(BOCA - .6, -borda), rua(BOCA - .6, borda)] + direita[::-1], y=y)
    beira = [rua(a, b) for a, b in ((BOCA - .6, -borda), (BOCA - .6, borda), (BOCA, borda), (BOCA, -borda))]
    poe(m, "Piso", PISO, shape_rampa_chao, pontos=beira, ys=(y, y, PRACA_Y - .02, PRACA_Y - .02))
    a0, a1 = 180 - fim, 360 + fim
    for r0, r1 in ((41.6, 42.5), (33.4, 34.0)):
        poe(m, "Friso", OURO, shape_arco_chao, a=volta_(r0, a0, a1, 54), b=volta_(r1, a0, a1, 54), y=y + .03)
    for i in range(70):  # a serrilha
        g = a0 + (a1 - a0) * (i + .5) / 70
        if abs(g - 180 - math.degrees(math.atan2(-BUEIRO[1], -BUEIRO[0]))) < math.degrees(BUEIRO[2] / math.hypot(*BUEIRO[:2])) + .9:
            continue  # em cima do bueiro o piso é liso
        poe(m, "Piso2", PISO2, shape_arco_chao, a=volta_(34.9, g - .85, g + .85, 1), b=volta_(40.8, g - .85, g + .85, 1), y=y + .03)
    # a moeda do meio
    c = lp.place((0, 0, MOEDA_Z))
    todo = lambda r, n: [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]  # noqa: E731
    poe(m, "MoedaB", OURO2, shape_chao, c, pontos=todo(MOEDA_R, 44), y=y + .03)
    poe(m, "Friso", OURO, shape_chao, c, pontos=todo(MOEDA_R - 1.5, 40), y=y + .06)
    for i in range(44):
        a = 360 * i / 44
        poe(m, "Friso", OURO, shape_arco_chao, c, a=[(q * math.cos(math.radians(a + d)), q * math.sin(math.radians(a + d))) for q, d in ((MOEDA_R - 1.2, -1.7), (MOEDA_R - 1.2, 1.7))],
            b=[(q * math.cos(math.radians(a + d)), q * math.sin(math.radians(a + d))) for q, d in ((MOEDA_R - .3, -1.7), (MOEDA_R - .3, 1.7))], y=y + .06)
    poe(m, "MoedaB", OURO2, shape_arco_chao, c, a=todo(MOEDA_R - 2.7, 40) + todo(MOEDA_R - 2.7, 40)[:1], b=todo(MOEDA_R - 2.3, 40) + todo(MOEDA_R - 2.3, 40)[:1], y=y + .09)
    poe(m, "MoedaB", OURO2, shape_chao, c, pontos=[(1.3 * u, v) for u, v in todo(4.7, 26)], y=y + .09)
    for s in (-1, 1):
        poe(m, "Escuro", TINTA, shape_chao, c, pontos=[(s * 2.35 + .72 * u, v) for u, v in todo(1.5, 14)], y=y + .12)
    # a beirada baixa e redonda, que acaba nos marcos da boca
    for lado, n in ((-1, 8), (1, 28)):
        poe(m, "Pedra", PEDRA, shape_faixa, linha=beirada(lado, 0, n), fechada=False,
            perfil=[(.7, PRACA_Y - .1), (.7, y + .16), (.42, y + .34), (-.42, y + .34), (-.8, y + .12), (-.8, y - .05)])
    for lado in (-1, 1):
        x, z = rua(ma, lado * mb)
        m.lathe("Pedra", PEDRA, [(mr, PRACA_Y - .1), (mr, y + .12), (mr - .38, y + .34)], (x, 0, z), segments=22)
        for i in range(3):
            d = .12 * math.sin(2.4 * i + lado)
            moeda(m, lp.place((x + d, y + .32 + .86 * i, z - d), (0, 19 * i, 0)), 2.1, .86, 16, 14, cores=(OURO3, OURO), dente=.13, quina=(.26, .2), baixo=False, cima=i == 2)
        poe(m, "Friso", OURO, shape_faixa, lp.place((x, y + 2.85, z)), linha=elipse(0, 0, 1.0, 1.0, 12), perfil=[(.15, 0), (.15, .3), (-.2, .5)])
        m.sphere("Lampada", ACESA, 1.12, (x, y + 4.05, z), segments=12, rings=8)
    m.pivot()
    return m


def shape_chao(bm, pontos, y):
    face(bm, [bm.verts.new((x, y, z)) for x, z in pontos], (0, 1, 0))


def shape_rampa_chao(bm, pontos, ys):
    face(bm, [bm.verts.new((x, y, z)) for (x, z), y in zip(pontos, ys)], (0, 1, 0))


def shape_arco_chao(bm, a, b, y):
    va, vb = [[bm.verts.new((x, y, z)) for x, z in q] for q in (a, b)]
    for k in range(len(a) - 1):
        face(bm, [va[k], va[k + 1], vb[k + 1], vb[k]], (0, 1, 0))


# ------------------------------------------------------------------------------------------------- o nome
def letreiro(m, lingua, letras, w0, fundo, bisel, lugar):
    """As letras douradas: a cara é do rótulo Nome<idioma>, que acende de noite, e a grossura do Contorno<idioma>, que não acende (como nos
    letreiros das lojas: com a letra inteira acesa, ela vira um borrão)."""
    for q in letras:
        for parte in q["partes"]:
            kw = dict(parte=parte, w0=w0, w1=w0 + fundo, bisel=L._cabe(parte, bisel))
            L.junta(m, "Contorno" + lingua, OURO2, L.shape_chapa, lugar, "", so="lado", **kw)
            L.junta(m, "Nome" + lingua, OURO3, L.shape_chapa, lugar, "", so="cara", **kw)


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
            letreiro(m, lingua, letras, w, 1.0, .2, L.OLHA_Z)

    for lingua in linhas:
        m.separate("Contorno" + lingua)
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
CORAL, ROXO, VERDE, TELA = (214, 98, 82), (112, 96, 196), (74, 178, 134), (198, 226, 172)
ALTA, BAIXA, NUMERO = (92, 206, 112), (240, 84, 74), (255, 238, 178)


def chato(m, rotulo, cor, pontos, w, lugar=None):
    """Um polígono plano na fachada, em (u, v) de quem lê da rua (u para a direita), a w studs do meio da torre."""
    poe(m, rotulo, cor, shape_poligono, lugar, pontos=[(-u, v) for u, v in pontos], z=-w)


def placa(m, rotulo, cor, pontos, w0, w1, bisel):
    """O mesmo polígono com grossura e a beirada chanfrada."""
    L.junta(m, rotulo, cor, L.shape_chapa, L.OLHA_Z, parte=[pontos], w0=w0, w1=w1, bisel=bisel)


def quadro(u, v, larg, alt, canto=0.0, passos=1):
    return [(u + a, v + b) for a, b in E.regua(larg, alt, canto, passos)]


def oval(u, v, ru, rv, n):
    return [(u + ru * math.cos(2 * math.pi * k / n), v + rv * math.sin(2 * math.pi * k / n)) for k in range(n)]


SEGMENTOS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def numero(m, rotulo, cor, texto, h, u, v, w):
    """Um número de mostrador (sete traços por algarismo), com o meio em (u, v): quase não pesa e lê de longe."""
    a, t, f, n = h * .56, h * .17, h * .02, h / 2
    traco = {"a": [(f, h), (a - f, h), (a - t - f, h - t), (t + f, h - t)], "d": [(f, 0), (a - f, 0), (a - t - f, t), (t + f, t)],
             "b": [(a, h - f), (a, n + f), (a - t, n + t / 2 + f), (a - t, h - t - f)], "c": [(a, f), (a, n - f), (a - t, n - t / 2 - f), (a - t, t + f)],
             "f": [(0, h - f), (0, n + f), (t, n + t / 2 + f), (t, h - t - f)], "e": [(0, f), (0, n - f), (t, n - t / 2 - f), (t, t + f)],
             "g": [(t + f, n + t / 2), (a - t - f, n + t / 2), (a - t - f, n - t / 2), (t + f, n - t / 2)]}
    passo = a + h * .2
    u0 = u - (passo * len(texto) - h * .2) / 2
    for i, ch in enumerate(texto):
        for q in SEGMENTOS[ch]:
            chato(m, rotulo, cor, [(u0 + i * passo + x + .1 * y, v - h / 2 + y) for x, y in traco[q]], w)


def porta_redonda(m, f, meia=2.6, pe=0.0, alto=3.0, vidro=VIDRO):
    """A porta de topo redondo com o aro dourado, na fachada a f studs do meio."""
    chato(m, "Porta", vidro, [(-meia, pe), (meia, pe)] + arco(0, pe + alto, meia, 0, 180, 8), f + .16)
    linha = [(x, y, nx, 0 if y == pe else ny) for x, y, nx, ny in vao(meia, pe, pe + alto + meia, 6)]  # o aro desce reto até o chão
    poe(m, "Ouro", OURO, shape_faixa, lp.place((0, 0, -f)) @ DEITA, linha=linha, fechada=False, perfil=[(.62, 0), (.55, .5), (.1, .55), (0, .16)])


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
    # o reflexo do céu
    for i, (x, dx) in enumerate(((-7.2, 2.6), (6.4, 2.6))):
        for k in range(1, 5, 2):
            a = 7.9 + andar * (k + i)
            poe(m, "Reflexo", REFLEXO, shape_poligono, z=f - .06, pontos=[(x - 1.1, a + .2), (x + .5, a + .2), (x + .5 + dx, a + andar - 1.6), (x - 1.1 + dx, a + andar - 1.6)])
    # umas salas acesas: na frente, dos lados da gravata, e nos dois lados da torre
    for u, k in ((-10.0, 1), (4.6, 0), (9.2, 3), (-5.0, 4), (10.0, 5), (-9.6, 5)):
        chato(m, "Janela", ACESA, quadro(u, 7.9 + andar * k + 2.5, 3.0, 3.6), -f + .07)
    for lado in (-1, 1):
        for u, k in ((-3.4, 0), (3.0, 1), (-2.6, 3), (3.6, 4), (0.4, 5)):
            chato(m, "Janela", ACESA, quadro(u * lado, 7.9 + andar * k + 2.5, 3.0, 3.6), w + .07, lp.place((0, 0, 0), (0, 90 * lado, 0)))
    porta_redonda(m, -f)
    m.pivot()
    return m


def torre2():
    """A pilha de moedas de vidro: seis moedas grossas, umas tortas (a de cima quase escorrega), com a beirada de ouro."""
    m = lp.Model("TorreFinanceira2", 1500, view=(.7, .25, -1.0), sharp=VIVA)
    fora = ((0, 0, 13.4, 0), (.6, -.3, 12.7, 0), (-1.0, .5, 12.2, 0), (.8, .6, 11.6, 0), (-.3, -.8, 11.0, 0), (1.5, .2, 10.4, -4.5))
    m.lathe("Pedra", PEDRA, [(14.3, -.05), (14.3, .9), (13.6, 1.4), (0, 1.4)], segments=18)
    y, h = 1.3, 11.0
    for i, (x, z, r, cai) in enumerate(fora):
        lugar = lp.place((x, y + (.5 if cai else 0), z), (0, 7 * i, cai))
        moeda(m, lugar, r, h, 24, 16, ("Ouro", "Vidraca"), (OURO, VERDE), dente=.62, quina=(.95, 1.0), baixo=i > 0, cima=True)
        for k in range(24):  # as janelas acesas, em pé nos dentes da moeda
            if (k * 7 + i * 5) % 24 in (1, 6, 13):
                a = 360 * (k + .25) / 24
                chato(m, "Janela", ACESA, quadro(0, h / 2 + (1.6 if k % 2 else -1.4), 1.5, 3.4, .5), r + .1, lugar @ lp.place((0, 0, 0), (0, a, 0)))
        y += h
    porta_redonda(m, 13.62, pe=1.3, alto=3.3, vidro=MARINHO)
    m.pivot()
    return m


def torre3():
    """A Bolsa, a baixa e larga da rua: canto bem redondo, o telão dos números na frente (sobe o pastel, cai o chinelo, o porquinho dispara) e,
    no lugar do telhado, a campainha de balcão que abre o pregão."""
    m = lp.Model("TorreFinanceira3", 1500, view=(.7, .25, -1.0), sharp=VIVA)
    w, d = 23.0, 13.0
    linha = volta(-w, w, -d, d, 8.0, 6.0, 4)
    poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, perfil=[(.6, -.05), (.6, .9), (.1, 1.4)])
    poe(m, "Terreo", MARINHO, shape_faixa, linha=linha, perfil=[(.1, 1.4), (.1, 7.0)])
    poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, perfil=[(.1, 7.0), (1.4, 7.4), (1.4, 8.3), (0, 8.8)])
    poe(m, "Parede", CORAL, shape_faixa, linha=linha, perfil=[(0, 8.8), (0, 21.2)])
    poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, perfil=[(0, 21.2), (1.1, 21.9), (1.1, 23.0), (.6, 23.4), (-.8, 23.4)])
    poe(m, "Pedra", PEDRA, shape_tampa, linha=linha, d=-.8, y=23.38)
    # a campainha: o pé escuro, a cúpula de ouro com a beirada virada e o botão
    m.lathe("Terreo", MARINHO, [(12.2, 23.3), (12.2, 24.6), (11.5, 25.0)], segments=22)
    m.lathe("Ouro", OURO, [(11.7, 24.9), (11.7, 25.5), (10.7, 26.0), (10.2, 28.0), (8.4, 30.8), (5.0, 32.8), (1.4, 33.5)], segments=22)
    m.lathe("Terreo", MARINHO, [(1.3, 33.3), (1.1, 35.0)], segments=10)
    m.lathe("Ouro", OURO, [(1.0, 34.7), (2.5, 35.1), (2.6, 35.8), (1.6, 36.6), (0, 36.8)], segments=12)
    # o telão, com a moldura dourada
    f, cv, larg, alt = d + .9, 14.9, 30.0, 10.6
    borda = quadro(0, cv, larg, alt, 1.6, 2)
    placa(m, "Terreo", MARINHO, borda, d - .1, f, .3)
    m.loop("Ouro", OURO, [(-u, v, -d - .5) for u, v in borda], .5, .62, normal=(0, 0, -1), segments=6)
    for u in (-4.9, 4.9):
        chato(m, "Janela", NUMERO, quadro(u, cv, .16, 8.2), f + .06)
    for u, sobe, texto in ((-9.8, 1, "85"), (0, 0, "29"), (9.8, 1, "999")):
        numero(m, "Janela", NUMERO, texto, 3.5, u, cv - 2.3, f + .1)
        t = 1 if sobe else -1
        chato(m, "Alta" if sobe else "Baixa", ALTA if sobe else BAIXA, [(u + 2.2 + a, cv + 2.6 + t * b) for a, b in ((-1.35, -1.0), (1.35, -1.0), (0, 1.35))], f + .1)
    u, v = -11.9, cv + 2.6  # o pastel, com as pregas da borda
    chato(m, "Ouro", OURO, [(u - 1.9, v - 1.0)] + [(u + 1.9 * math.cos(math.radians(a)), v - 1.0 + 2.3 * math.sin(math.radians(a))) for a in range(0, 180, 30)], f + .1)
    for a in range(20, 170, 35):
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        chato(m, "Baixa", BAIXA, [(u + 1.75 * x - .13 * y, v - 1.0 + 2.1 * y + .13 * x), (u + 1.75 * x + .13 * y, v - 1.0 + 2.1 * y - .13 * x),
                                  (u + 1.3 * x + .13 * y, v - 1.0 + 1.55 * y - .13 * x), (u + 1.3 * x - .13 * y, v - 1.0 + 1.55 * y + .13 * x)], f + .15)
    u = -2.1  # o chinelo
    chato(m, "Alta", ALTA, [(u - .75, v - 1.75), (u + .1, v - 1.9), (u + .72, v - 1.5), (u + .7, v - .2), (u + 1.05, v + .9), (u + .6, v + 1.75), (u - .4, v + 1.8),
                            (u - .95, v + 1.0), (u - .7, v - .3)], f + .1)
    for x in (-.78, .85):
        chato(m, "Ouro", OURO, [(u - .02, v + 1.25), (u + .22, v + 1.1), (u + x + .1, v - .35), (u + x - .14, v - .35)], f + .16)
    chato(m, "Rosa", ROSA, oval(7.7, v, 1.95, 1.5, 12), f + .1)  # o porquinho
    for x in (-.65, .65):
        chato(m, "Terreo", MARINHO, oval(7.7 + x, v, .3, .52, 6), f + .16)
    # a porta larga e as janelas do térreo e dos lados
    porta_redonda(m, d + .1, 3.2, 0.0, 2.6)
    for u in (-12.4, -7.8, 7.8, 12.4):
        chato(m, "Janela", ACESA, quadro(u, 4.2, 3.2, 3.4, .6), d + .17)
    for lado in (-1, 1):
        for u in (-3.2, 3.2):
            chato(m, "Janela", ACESA, quadro(u, 15.0, 3.8, 6.2, 1.2), w + .07, lp.place((0, 0, 0), (0, 90 * lado, 0)))
    m.pivot()
    return m


def torre4():
    """O prédio-calculadora: as teclas são as janelas (uma delas é o focinho), o mostrador marca um milhão e do alto sai a bobina de papel."""
    m = lp.Model("TorreFinanceira4", 1500, view=(.7, .25, -1.0), sharp=VIVA)
    w, d, alt = 12.0, 7.6, 40.0
    m.add("Parede", ROXO, lp.shape_slab, lp.place((0, alt / 2 + .4, 0)), outline=E.regua(2 * w, alt, 3.0, 3), depth=2 * d, plane="XY", bevel=.9, segments=1)
    poe(m, "Pedra", PEDRA, shape_faixa, linha=volta(-w - .4, w + .4, -d - .5, d + .5, 2.6, 2.6, 2), perfil=[(.4, -.05), (.4, 1.0), (-.9, 1.6)])
    # o mostrador
    placa(m, "Terreo", MARINHO, quadro(0, 33.6, 20.0, 7.6, 1.3, 2), d - .1, d + .5, .25)
    chato(m, "Janela", TELA, quadro(0, 33.6, 17.6, 5.4, .5), d + .56)
    numero(m, "Terreo", MARINHO, "1000000", 3.3, -.1, 33.6, d + .64)
    # as teclas: 7 8 9, 4 5 6, 1 2 3, 0 e o focinho; na direita as contas, e o igual
    for i, fila in enumerate(("789/", "456x", "123-", "0o=+")):
        for j, ch in enumerate(fila):
            u, v = -7.5 + 5.0 * j, 26.4 - 5.2 * i
            rot, cor = ("Janela", ACESA) if ch in "0123456789" else ("Rosa", ROSA) if ch == "o" else ("Alta", ALTA) if ch == "=" else ("Ouro", OURO)
            tecla = quadro(u, v, 4.1, 4.1, .9)
            placa(m, rot, cor, tecla, d - .1, d + .75, .32)
            k = d + .82
            if ch.isdigit():
                numero(m, "Terreo", MARINHO, ch, 2.2, u - .1, v, k)
            elif ch == "o":
                for x in (-.75, .75):
                    chato(m, "Terreo", MARINHO, oval(u + x, v, .42, .72, 6), k)
            else:
                barras = {"/": ((0, 0, 1.9, .42), (0, .95, .5, .5), (0, -.95, .5, .5)), "-": ((0, 0, 1.9, .46),), "+": ((0, 0, 2.0, .46), (0, 0, .46, 2.0)),
                          "=": ((0, .48, 2.0, .46), (0, -.48, 2.0, .46)), "x": ((0, 0, 2.3, .46), (0, 0, .46, 2.3))}[ch]
                g = math.radians(45 if ch == "x" else 0)
                for a, b, larg, h in barras:
                    chato(m, "Terreo", MARINHO, [(u + x * math.cos(g) - y * math.sin(g), v + x * math.sin(g) + y * math.cos(g)) for x, y in quadro(a, b, larg, h)], k)
    # a bobina: a fita sobe da fenda, vira por cima e cai para a frente, com a ponta picotada
    onda = [(2.6, 39.6), (3.0, 43.0), (2.2, 46.4), (-.4, 48.6), (-3.6, 48.4), (-5.8, 46.2), (-6.6, 43.6)]
    poe(m, "Papel", CREME, shape_bobina, pontos=onda, x0=-6.2, x1=6.2, grosso=.3, dentes=6)
    m.box("Terreo", MARINHO, (14.6, 1.0, 3.0), (0, alt + .5, 2.6), bevel=.3)
    for k, larg in enumerate((8.6, 6.4, 7.6)):  # a conta impressa
        t = .3 + .27 * k
        (z0, y0), (z1, y1) = onda[-3], onda[-1]
        z, y = z0 + (z1 - z0) * t, y0 + (y1 - y0) * t
        poe(m, "Terreo", MARINHO, shape_tapete, corte=[(z - .34, y - .28), (z - .34 + .1, y + .28)], x0=-larg / 2, x1=larg / 2, fora=((0, .3, -1),))
    for lado in (-1, 1):
        for i, u in enumerate((-3.0, 3.0, -3.0, 3.0)):
            chato(m, "Janela", ACESA, quadro(u, 9.0 + 7.6 * i, 3.0, 3.8, .7), w + .07, lp.place((0, 0, 0), (0, 90 * lado, 0)))
    porta_redonda(m, d, 2.3, .4, 2.6)
    m.pivot()
    return m


def shape_bobina(bm, pontos, x0, x1, grosso, dentes):
    """Uma fita de papel com grossura pela linha [(z, y)...], de x0 a x1; a ponta termina em `dentes` picotes."""
    n = len(pontos)
    lado = []
    for i, p in enumerate(pontos):
        q, r = Vector(pontos[max(i - 1, 0)]), Vector(pontos[min(i + 1, n - 1)])
        t = (r - q).normalized()
        lado.append(Vector((-t.y, t.x)))  # a cara de fora da curva
    fora, dentro = [[[bm.verts.new((x, p[1] + s * grosso / 2 * k.y, p[0] + s * grosso / 2 * k.x)) for x in (x0, x1)] for p, k in zip(pontos, lado)] for s in (1, -1)]
    for i in range(n - 1):
        k = lado[i] + lado[i + 1]
        face(bm, [fora[i][0], fora[i][1], fora[i + 1][1], fora[i + 1][0]], (0, k.y, k.x))
        face(bm, [dentro[i][0], dentro[i][1], dentro[i + 1][1], dentro[i + 1][0]], (0, -k.y, -k.x))
        for j, sx in ((0, -1), (1, 1)):
            face(bm, [fora[i][j], fora[i + 1][j], dentro[i + 1][j], dentro[i][j]], (sx, 0, 0))
    (z0, y0), (z1, y1) = pontos[-2], pontos[-1]
    t, larg = Vector((z1 - z0, y1 - y0)).normalized() * .8, (x1 - x0) / dentes
    k = lado[-1]
    for i in range(dentes):  # os picotes: um triângulo de cada lado da fita
        for s in (1, -1):
            z, y = z1 + s * grosso / 2 * k.x, y1 + s * grosso / 2 * k.y
            a, b, c = [bm.verts.new(q) for q in ((x0 + larg * i, y, z), (x0 + larg * (i + 1), y, z), (x0 + larg * (i + .5), y1 + t.y, z1 + t.x))]
            face(bm, [a, b, c], (0, s * k.y, s * k.x))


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
ARCO_BARRAS = ((15.4, 24.9, 1), (22.7, 27.6, 2), (30.0, 29.8, 3), (37.0, 34.8, 5))  # as barras do gráfico: (u, topo, andares)
# onde se escreve à mão, no jeito do plaquinhas.json: u para a direita de quem lê, v para cima, w para fora; larg e alt da tábua, giro em graus
ARCO_FRASES = {"plaquinha": {"u": 36.9, "v": 8.0, "w": 2.6, "larg": 6.2, "alt": 4.6, "giro": -3},
               "costas": [{"u": .7, "v": 16.9, "w": -.62, "larg": 32.0, "alt": 5.6, "giro": -1}]}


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
    """O pilar do arco: a mesma pilha de moedas das colunas do Banco, na medida da entrada (na beira de fora da calçada, que acaba em 34,95)."""
    u, h = ARCO_MEIO * lado, 2.3
    m.lathe("Pedra", PEDRA, [(2.7, -.05), (2.7, .5), (2.5, .85), (2.35, 1.1)], E.P(u, 0, 0), segments=15)
    m.cylinder("MoedaC", OURO2, 18.0, 1.85, E.P(u, 10.2, 0), segments=11)
    for i in range(8):
        torto = i == torta
        lugar = lp.place(E.P(u + lado * (.32 if torto else .05 * math.sin(i * 2.4)), 1.05 + h * i, .3 if torto else .05 * math.cos(i * 1.7)),
                         (-3.0 * lado if torto else 0, i * 7.0, 2.2 if torto else 0))
        moeda(m, lugar, 2.15, h, 16, 12, cores=(OURO3, OURO), dente=.15, quina=(.3, .27), baixo=torto or i - 1 == torta, cima=torto or i + 1 == torta)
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
    b("Pombo", cinza, 0, 3.0, -.1, 1.85, 1.95, 1.7, 0, 12, 7)
    b("Pombo2", cinza2, 0, 1.9, -2.0, .95, .36, 1.6, 0, 9, 5)
    b("Camisa", branco, 0, 3.15, .42, 1.22, 1.55, 1.34, 0, 11, 6)
    b("Pescoco", roxo, 0, 4.42, -.02, 1.42, .95, 1.32, 0, 11, 6)
    b("Pescoco2", verde, 0, 5.12, .05, 1.22, .9, 1.16, 0, 11, 6)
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
    b(g, cinza, 0, 6.3, .1, 1.36, 1.3, 1.3, 0, 12, 7)
    E.mascara(m, g, *q(0, 6.3, .1), 1.36 * s, 1.3 * s, 1.3 * s, [(-.46, .84), (.46, .84)], olha=(.2, -.05), sobe=.16, alt=.6, gordo=1.0, no=-1)
    for l in (-1, 1):  # os óculos redondos
        m.torus(g, OURO, .56 * s, .1 * s, pos=E.P(*q(.63 * l, 6.5, 1.56)), rot=(0, 0, 90), segments=11, tube_segments=3)
    E.tubo(m, g, OURO, [q(-.12, 6.6, 1.62), q(.12, 6.6, 1.62)], .09 * s, 4, 0)
    b(g, branco, 0, 5.98, 1.36, .4, .24, .3, 0, 8, 5)
    E.tubo(m, g, laranja, [q(0, 5.86, 1.2), q(0, 5.74, 1.85), q(0, 5.5, 2.25)], [.36 * s, .26 * s, .1 * s], 7, 1)
    for a, gi in ((-.3, 26), (.02, 2), (.34, -22)):
        b(g, cinza2, a, 7.62, -.1, .16, .46, .18, gi, 6, 4)
    E.inclina(m, g, q(0, 5.3, 0), E.G(0, -10, 13))


def costas_do_arco(m, cv):
    """O que vê quem volta com o malote: um extrato de banco preso com fita nas costas do painel, com o picote, o carimbo do porco e o código de
    barras (a frase do meio é do jogo: ARCO_FRASES), as salas acesas do gráfico e o focinho na moeda do 6."""
    verso = L.OLHA_X @ lp.place((0, cv, 0), (0, 180, 0))  # u para a direita de quem lê por trás, w para fora

    def chapa(rotulo, cor, pts, w0, w1=None, pos=(0, 0), giro=0.0):
        L.junta(m, rotulo, cor, L.shape_chapa, verso @ lp.place((*pos, 0), (0, 0, giro)), parte=[pts], w0=w0, w1=w0 if w1 is None else w1)

    x, h, n = 23.4, 6.6, 6
    dentes = [q for i in range(n) for q in ((x, -h / 2 + h * i / n), (x + .9, -h / 2 + h * (i + .5) / n))] + [(x, h / 2)]
    chapa("Extrato", CREME, dentes + [(-a, -b) for a, b in dentes], .45, .62, giro=1)
    for v in (-2.75, 2.75):  # as linhas pontilhadas da impressora
        for k in range(9):
            chapa("Impresso", MARINHO, quadro(-14.5 + 3.45 * k, v, 1.9, .2), .65, giro=1)
    u = 15.6
    for larg, vao_ in ((.5, .3), (.24, .26), (.74, .3), (.24, .3), (.5, .26), (.24, .26), (.24, .34), (.74, .3), (.5, 0)):  # o código de barras
        chapa("Impresso", MARINHO, quadro(u + larg / 2, 0, larg, 3.9), .65, giro=1)
        u += larg + vao_
    for cor, ru, rv, k, w in ((ROSA2, 2.35, 2.35, 16, .65), (CREME, 1.98, 1.98, 16, .67), (ROSA2, 1.5, 1.15, 12, .69)):  # o carimbo
        chapa("Carimbo", cor, oval(-19.4, 0, ru, rv, k), w, giro=1)
    for k in (-1, 1):
        chapa("Carimbo", CREME, oval(-19.4 + .55 * k, 0, .26, .46, 7), .71, giro=1)
        chapa("Durex", FITA, quadro(0, 0, 4.4, 1.5), .6, .68, (22.4 * k, 3.1), -36 * k)
    for u, topo, n in ARCO_BARRAS:
        for k in range(n):
            for l in (-1, 1):
                chapa("Lampada", (255, 236, 170), E.regua(1.15, 1.5, .3, 1), 1.7, pos=(-u + l * .95, topo - 1.75 - 2.5 * k - cv))
    c = (ARCO_MEIO, 24.9 - cv)  # a moeda do 6, do outro lado: o focinho no fundo da cara dela
    chapa("MoedaB", OURO2, oval(0, 0, 2.3, 1.75, 16), .46, .72, pos=c)
    for k in (-1, 1):
        chapa("Seis", MARINHO, oval(.9 * k, 0, .42, .72, 8), .77, pos=c)


def arco_financeiro():
    """A entrada da zona 6, irmã das do Entradas.py (a cara para -X, os pilares em z = ±37, nada sobre a rua abaixo de 12): os pilares são pilhas de
    moedas, a placa é um painel da bolsa com a fita de cotação, o gráfico sobe do lado direito até passar da placa e o pombo executivo aponta
    para ele. O meio fica aberto em cima da placa: é por ali que se vê o porco do Banco lá no fundo. Nas costas, um extrato."""
    m = lp.Model("ArcoFinanceiro", 12000, view=E.VIEW, sharp=VIVA)
    for rotulo in ("NomePt", "NomeEn", "ContornoPt", "ContornoEn", "Lampada"):
        m.separate(rotulo)
    pilar_moedas(m, -1, 5)
    pilar_moedas(m, 1, 3)
    # a placa: o painel, a moldura redonda e os dois braços de cada lado até os pilares
    cv, larg, alt = 16.9, 62.0, 8.6
    E.chapa(m, "Painel", MARINHO, E.regua(larg, alt, 2.0, 4), -.45, .45, 0, (0, cv), costas=True)
    m.loop("Ouro", OURO, [E.P(x, cv + y, 0) for x, y in E.regua(larg, alt, 2.0, 4)], .5, .62, normal=(1, 0, 0), segments=6)
    for l in (-1, 1):
        for v in (14.6, 19.0):
            E.tubo(m, "Ouro", OURO, [(l * 30.8, v, 0), (l * 35.4, v, 0)], .42, 8, 0)
    # o nome e, embaixo dele, a fita de cotação: sobe, desce, sobe (mais sobe que desce)
    for lingua, texto in (("Pt", "CENTRO FINANCEIRO"), ("En", "FINANCIAL DISTRICT")):
        letras = L.escreve(texto, "TitanOne-Regular", 4.7, (0, 17.9), 56.0, espaco=1.04, tol=.028)
        letreiro(m, lingua, letras, .45, .85, .17, L.OLHA_X)
    E.chapa(m, "Fita", (60, 82, 146), E.regua(57.0, 1.7, .6, 2), .45, .54, 0, (0, 14.1))
    for k, sobe in enumerate((1, 1, 0, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1)):
        t = 1 if sobe else -1
        E.chapa(m, "Alta" if sobe else "Baixa", NOTA if sobe else (232, 74, 66), [(-.68, -.46 * t), (.68, -.46 * t), (0, .58 * t)], .54, .66, 0, (-26.4 + 4.4 * k, 14.1))
    # o gráfico: quatro barras de vidro com janelas e a seta que sobe por cima delas
    E.caixa(m, "Pedra", PEDRA, 21.3, 21.75, 0, 23.2, .95, 4.3, 0, .3)  # a prateleira em que o gráfico se apoia
    for u, topo, n in ARCO_BARRAS:
        pe = 20.4 if u == ARCO_MEIO else 22.0  # a última fica em cima do pilar
        E.caixa(m, "Barra", VIDRO, u, (pe + topo) / 2, 0, 4.7, topo - pe, 3.3, 0, .6)
        E.caixa(m, "Pedra", PEDRA, u, topo + .1, 0, 5.2, .7, 3.8, 0, .25)
        for k in range(n):
            for l in (-1, 1):
                E.chapa(m, "Lampada", (255, 236, 170), E.regua(1.15, 1.5, .3, 1), 1.7, 1.7, 0, (u + l * .95, topo - 1.75 - 2.5 * k))
    linha = [(9.0, 22.9), (15.6, 27.0), (20.4, 25.6), (27.2, 31.6), (31.4, 30.0), (37.8, 36.9)]
    E.chapa(m, "Seta", NOTA, [tuple(p) for p in lp.rounded_outline(quebrada(linha, 1.9), .3, steps=2)], 1.55, 2.95, .22, costas=True)
    d = (Vector(linha[-1]) - Vector(linha[-2])).normalized()
    n, c = Vector((-d.y, d.x)), Vector(linha[-1])
    ponta = [tuple(c + d * 4.0), tuple(c + n * 2.7 - d * .6), tuple(c - n * 2.7 - d * .6)]
    E.chapa(m, "Seta", NOTA, [tuple(p) for p in lp.rounded_outline(ponta, .55, steps=2)], 1.45, 3.05, .24, costas=True)
    m.sphere("Ouro", OURO, 1.45, E.P(9.0, 22.5, 1.6), segments=13, rings=8)
    # o 6 é uma moeda de pé em cima do pilar da esquerda
    cu, cv6 = -ARCO_MEIO, 24.9
    lugar = lp.place(E.P(cu, cv6, -.7), (0, 0, 90))
    moeda(m, lugar, 4.5, 1.5, 28, 22, ("MoedaA", "MoedaB"), (OURO3, OURO2), dente=.2, quina=(.32, .28), aba=.6, fundo=.24)
    L.corpo(m, "Seis", L.escreve("6", "TitanOne-Regular", 5.4, (cu, cv6), tol=.015), MARINHO, .5, .5, bisel=.14, lugar=L.OLHA_X)
    pombo(m, -20.5, 21.3, .1, 1.22)
    costas_do_arco(m, cv)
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
    return [predio(), porco(), nome(), praca(), arco_financeiro(), poste(), vaso(), torre1(), torre2(), torre3(), torre4()]


if __name__ == "__main__":
    lp.run(build)
