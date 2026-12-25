"""A FUGA DA CADEIA: a cela de brinquedo da DELEGACIA DA AVENIDA, o cachorro que toma conta dela e o que a pessoa usa para fugir (Shared/JailRules e
Game/Jail decidem; aqui é só a arte). Chão em y = 0, a peça Pivot na origem.

  Cela            a origem no meio da cela, no chão; 12 x 12 por dentro e 9 de altura. A porta de grade fica do lado -Z e, atrás dela, o corredor (Z de -7
                  a -12), quente e amarelo, para a cela ficar azul de lua. Só o lado de dentro das paredes existe: de fora vê-se através delas.
                  Rótulos: Parede, Teto, Piso, Grade (sobe em Y), Barra1 a Barra3 (da janela), Ceu (a lua lá fora), Ladrilho (o piso solto, com o X de giz)
                  e Buraco (embaixo dele), Beliche, Poster (e o Rombo que ele tapa), Relogio, Ponteiro, Placa (lousa lisa: o que falta para a próxima
                  colher), Riscos (a pedra lisa das fugas), Corredor, Luminaria e Lampada. As medidas estão nas constantes daqui de baixo.
  SargentoBigode  o buldogue de quepe e bigodão, deitado, de focinho para +Z. E é a esquerda dele (+X), D a direita (-X). OlhoE e OlhoD são as
                  PÁLPEBRAS, fechadas: girando em X (OLHO_ABRE graus) o olho aparece. As juntas estão em JUNTAS.
  ColherPau, ColherFerro, ColherOuro, ColherDiamante   1,9 de comprimento, o cabo para +Y e a concha para baixo; a origem é o meio do cabo (a mão)
  Serrote         a origem no cabo; a lâmina vai para -Z e os dentes olham para -Y
  VaraAnzol       a origem na mão; a vara vai para -Z e o anzol fica na ponta (ANZOL)
  ChaveDelegacia  a origem na argola, por onde ela pendura; os dentes para -Y
  TampaFlor       o ladrilho de volta no lugar, com a flor: a mesma origem do Ladrilho (o meio dele, no nível do chão)

Rodar: python3 avenida/art/blender/build_all.py Cadeia"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import LojinhasKit as k  # noqa: E402
from Bichinhos import aim, front_z, on_ball  # noqa: E402
from Corrida import shape_fofo  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from MalasAchados import FACETA, lapida  # noqa: E402
from Malas import (ACO, ACO2, BRANCO, CREME, LARANJA, METAL, NEON, OURO, OURO2, TINTA, VERMELHO, WOOD, Peca, Q, estrela, ret, roda,  # noqa: E402
                   shape_aneis, shape_casca, shape_figura, shape_piso, shape_retalho)

# ---- a cela: o contrato com o código
DENTRO, ALTO = 6.0, 9.0  # as faces de dentro das paredes em x e z = +-6; o teto
VAO = (4.2, 8.1)  # o vão da porta de grade: meia largura e altura
GRADE_Z, SOBE = -6.45, 8.2  # o plano da grade e quanto ela sobe para abrir
BARRAS = ((-0.86, 6.0, 5.9), (0.0, 6.0, 5.9), (0.86, 6.0, 5.9))  # o meio das barras da janela (Barra1 é a de -X)
LADRILHO = (3.0, 0.0, 1.0)
LADO = 2.2  # do ladrilho
RELOGIO = (5.8, 6.2, 0.0)  # o eixo do ponteiro (X): 24 graus por segundo, a favor do relógio = positivo em +X
PLACA = ((5.6, 2.95, 0.0), (3.3, 1.2))  # o meio da face lisa da lousa (olha para -X) e o tamanho dela (Z, Y)
RISCOS = ((4.2, 2.5, 5.9), (2.9, 2.5))  # o meio da pedra lisa dos risquinhos (olha para -Z) e o tamanho liso dela (X, Y)
POSTER = (4.15, 6.35, 5.84)
POMBO = (-0.43, 4.33, 6.62)  # o pé do pombo no peitoril (olha para -Z)
LUZ = (0.0, 6.7, -9.4)  # a lâmpada do corredor
FIM = -24.25  # a parede do fundo do corredor fica em z = -12 e só tem o lado de dentro: a câmera que olha de trás dela ainda vê piso, parede e teto até aqui
BARROTES = 6  # as barras da porta: poucas e gordas, com lugar para a vara passar e para ver o cachorro
VIEW = (0.5, 0.35, -1.4)

PEDRA, PEDRA2, PEDRA3, MASSA = C("8A94C8"), C("9FA9D8"), C("7681B6"), C("454E82")
FERRO, FERRO2 = C("5A648E"), C("3A4268")
MOSTARDA, MOSTARDA2 = C("F5B436"), C("C8821F")
MADEIRA, MADEIRA2, MADEIRA3 = C("C98A4B"), C("9A5F2E"), C("E6AE6C")
TERRA, TERRA2, TERRA3 = C("8A5636"), C("613A26"), C("38211A")
BARRO, BARRO2 = C("E08A56"), C("B86238")


# ------------------------------------------------------------------------------------------------------------------------------- o pincel


def encolhe(cantos, d):
    """Os cantos de um polígono convexo, no sentido anti-horário, `d` para dentro."""
    out, n = [], len(cantos)
    for i in range(n):
        p, a, b = Vector(cantos[i]), Vector(cantos[i - 1]), Vector(cantos[(i + 1) % n])
        d1, d2 = (p - a).normalized(), (b - p).normalized()
        n1, n2 = Vector((-d1.y, d1.x)), Vector((-d2.y, d2.x))
        out.append(tuple(p + (n1 + n2) * (d / max(1 + n1.dot(n2), 0.3))))
    return out


def shape_pedra(bm, cantos, fundo, r=0.35, passos=2, liso=False, borda=0.3, barriga=0.07, costas=False):
    """Uma pedra gordinha que sai da parede: os cantos (u, v) em w = 0, a beirada redonda até w = fundo e o meio estufado (liso: chato, para escrever).
    costas: fecha também o lado de w = 0, na que sai do lugar."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(cantos, cantos[1:] + cantos[:1])) < 0:
        cantos = cantos[::-1]
    aneis = []
    for d, w in ((0.0, 0.0), (borda * 0.5, fundo * 0.93)) if not liso else ((0.0, 0.0), (0.03, fundo * 0.75), (0.13, fundo)):
        aneis.append([bm.verts.new((u, v, w)) for u, v in lp.rounded_outline(encolhe(cantos, d), max(r - d * 0.5, 0.05), passos)])
    n = len(aneis[0])
    for a, b in zip(aneis, aneis[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if costas:
        bm.faces.new(aneis[0][::-1])
    if liso:
        bm.faces.new(aneis[-1])
        return
    meio = sum((v.co for v in aneis[-1]), Vector()) / n
    topo = bm.verts.new((meio.x, meio.y, fundo + barriga))
    for i in range(n):
        bm.faces.new((aneis[-1][i], aneis[-1][(i + 1) % n], topo))


def fofo(q, label, cor, size, pos=(0, 0, 0), rot=(0, 0, 0), k=3.0, n=3, molda=None, material=""):
    q.add(label, cor, shape_fofo, lp.place(pos, rot), material, size=size, k=k, n=n, molda=molda)


def bloco(q, label, cor, size, pos=(0, 0, 0), rot=(0, 0, 0), r=0.2, material="", segments=1):
    q.box(label, cor, size, pos, rot=rot, bevel=r, segments=segments, material=material)


def shape_plano(bm, pontos, para):
    """Faces chatas soltas (cada uma com os seus pontos), viradas para `para`."""
    for pts in pontos:
        f = bm.faces.new([bm.verts.new(p) for p in pts])
        f.normal_update()
        if f.normal.dot(Vector(para)) < 0:
            f.normal_flip()


def plano(q, label, cor, pontos, para, material=""):
    q.aberta(label, cor, shape_plano, material=material, pontos=pontos, para=para)


def fiada(rng, x0, x1, larg, folga=0.1):
    """Divide uma fileira de pedras de x0 a x1 em pedaços de uns `larg`, cada fileira com as juntas em outro lugar."""
    n = max(1, round((x1 - x0) / larg))
    cortes = [x0 + (x1 - x0) * (i + (rng.uniform(-0.17, 0.17) if 0 < i < n else 0)) / n for i in range(n + 1)]
    return [(a + folga / 2, b - folga / 2) for a, b in zip(cortes, cortes[1:])]


def pedras(q, label, rng, trechos, fundo=0.22, folga=0.12, cores=(PEDRA, PEDRA, PEDRA2, PEDRA3), passos=2):
    """As pedras de uma parede: trechos [(u0, u1, v0, v1, quantas)]. Nenhuma sai igual à outra: o canto, a altura e o tom mudam."""
    antes = None
    for u0, u1, v0, v1, quantas in trechos:
        for a, b in fiada(rng, u0, u1, (u1 - u0) / quantas, folga):
            cor = rng.choice([c for c in cores if c != antes] or cores)
            antes = cor
            j = lambda: rng.uniform(-0.05, 0.05)  # noqa: E731
            cantos = [(a + j(), v0 + folga / 2 + j()), (b + j(), v0 + folga / 2 + j()), (b + j(), v1 - folga / 2 + j()), (a + j(), v1 - folga / 2 + j())]
            q.aberta(label, cor, shape_pedra, cantos=cantos, fundo=fundo + rng.uniform(-0.04, 0.07), r=rng.uniform(0.3, 0.46), passos=passos)


# as quatro paredes vistas de dentro: (u para a direita de quem olha, v para cima, w para dentro da cela)
def na_parede(m, lado, recuo=0.2, meio=(0, 0, 0)):
    x, y, z = meio
    return {"+Z": lambda: Q(m, (x, y, DENTRO + recuo), (0, 180, 0)), "-Z": lambda: Q(m, (x, y, -DENTRO - recuo)),
            "+X": lambda: Q(m, (DENTRO + recuo, y, z), (0, -90, 0)), "-X": lambda: Q(m, (-DENTRO - recuo, y, z), (0, 90, 0))}[lado]()


# -------------------------------------------------------------------------------------------------------------------------------- a cela


def paredes(m):
    rng = random.Random(11)
    fora = DENTRO + 0.2
    linhas = ((0.0, 2.1), (2.1, 4.1), (4.1, 6.6), (6.6, 9.0))
    # as duas paredes dos lados
    for lado, quantas in (("-X", (4, 3, 4, 3)), ("+X", (3, 4, 3, 4))):
        q = na_parede(m, lado)
        plano(q, "Parede", MASSA, [[(-fora, -0.4, 0), (fora, -0.4, 0), (fora, ALTO + 0.1, 0), (-fora, ALTO + 0.1, 0)]], (0, 0, 1))
        pedras(q, "Parede", rng, [(-fora + 0.05, fora - 0.05, a, b, n) for (a, b), n in zip(linhas, quantas)], passos=1)
    # a do fundo, com a janela no meio e a pedra lisa dos risquinhos (u = -x)
    q = na_parede(m, "+Z")
    a, base, topo = 1.72, 4.3, 8.0
    plano(q, "Parede", MASSA, [[(-fora, -0.4, 0), (fora, -0.4, 0), (fora, base, 0), (-fora, base, 0)], [(-fora, base, 0), (-a, base, 0), (-a, topo, 0), (-fora, topo, 0)],
                               [(a, base, 0), (fora, base, 0), (fora, topo, 0), (a, topo, 0)], [(-fora, topo, 0), (fora, topo, 0), (fora, ALTO + 0.1, 0), (-fora, ALTO + 0.1, 0)]], (0, 0, 1))
    e = fora - 0.05
    pedras(q, "Parede", rng, [(-e, -2.55, 0, 1.0, 2), (-2.55, 2.55, 0, 2.1, 2), (2.55, e, 0, 2.1, 1), (-2.55, 2.55, 2.1, 3.95, 2), (2.55, e, 2.1, 4.1, 2),
                              (-e, -2.5, 4.1, 6.6, 1), (-e, -2.2, 6.6, 9, 2), (2.5, e, 4.1, 6.6, 1), (2.2, e, 6.6, 9, 2)])
    (x, y, z), (w, h) = RISCOS
    q.aberta("Riscos", C("5A649C"), shape_pedra, cantos=[(-x - w / 2 - 0.14, y - h / 2 - 0.15), (-x + w / 2 + 0.16, y - h / 2 - 0.12), (-x + w / 2 + 0.14, y + h / 2 + 0.16), (-x - w / 2 - 0.13, y + h / 2 + 0.13)],
             fundo=DENTRO + 0.2 - z, r=0.4, passos=2, liso=True)

    # a janela em arco: o batente de pedras claras, o peitoril e a grossura da parede
    meio_arco, r1, r2 = 6.28, a, 2.62
    arco = lambda r, w: [(r * math.cos(math.radians(t)), meio_arco + r * math.sin(math.radians(t)), w) for t in range(0, 181, 18)]  # noqa: E731
    q.aberta("Parede", C("5D679F"), shape_aneis, aneis=[[(-a, base, w), (a, base, w)] + arco(r1, w) for w in (0.02, -0.9)], dentro=True)
    q.aberta("Parede", MASSA, shape_retalho, frente=[arco(r1, 0.01), arco(2.5, 0.01)], para=(0, 0, 1))  # a massa entre as pedras do arco
    r1 = r1 / math.cos(math.radians(18))  # a pedra do arco é reta embaixo: ela encosta na curva pelo meio, sem tapar o redondo
    for i in range(5):
        t0, t1 = math.radians(36 * i + 1.6), math.radians(36 * (i + 1) - 1.6)
        fora_r = r2 + (0.16 if i == 2 else 0)
        cantos = [(r * math.cos(t), meio_arco + r * math.sin(t)) for r, t in ((r1, t0), (fora_r, t0), (fora_r, t1), (r1, t1))]
        q.aberta("Parede", PEDRA2 if i % 2 else C("B4BDE6"), shape_pedra, cantos=cantos, fundo=0.46 + 0.1 * (i == 2), r=0.2, passos=2, borda=0.26)
    for s in (-1, 1):
        q.aberta("Parede", PEDRA2, shape_pedra, cantos=[(s * a, base - 0.05), (s * r2, base - 0.05), (s * r2, meio_arco - 0.02), (s * a, meio_arco - 0.02)], fundo=0.46, r=0.2, passos=2, borda=0.26)
    fofo(q, "Parede", C("B4BDE6"), (5.7, 0.5, 1.0), (0, base - 0.2, 0.2), k=5, n=3)

    # os pilares e a verga da porta de grade: pedra dos dois lados
    q = Q(m)
    vx, vy = VAO
    for s in (-1, 1):
        for i, (y0, y1) in enumerate(((0, 2.1), (2.1, 4.1), (4.1, 6.15), (6.15, vy))):
            bloco(q, "Parede", (PEDRA2, PEDRA, PEDRA3, PEDRA)[(i + (s > 0)) % 4], (fora - vx + 0.1, y1 - y0 - 0.07, 0.98 + 0.08 * (i % 2)), (s * (vx + fora + 0.1) / 2, (y0 + y1) / 2, GRADE_Z), r=0.22)
        q.box("Parede", MASSA, (fora - vx - 0.06, vy + 0.4, 0.8), (s * (vx + fora + 0.06) / 2, vy / 2 - 0.2, GRADE_Z))
    q.box("Parede", MASSA, (2 * fora, ALTO - vy, 0.8), (0, (ALTO + vy) / 2 + 0.06, GRADE_Z))
    for i in range(5):
        larg = 2 * fora / 5
        bloco(q, "Parede", (PEDRA3, PEDRA2, PEDRA)[i % 3], (larg - 0.08, ALTO - vy + 0.3, 0.98 + 0.08 * (i % 2)), (-fora + larg * (i + 0.5), (ALTO + vy) / 2 + 0.17, GRADE_Z), r=0.22)


def ceu(m):
    """O que se vê pela janela: a noite, a lua gorda com o clarão em volta, as estrelas e os telhados com uma janela acesa."""
    q = na_parede(m, "+Z", 1.6)
    tons = (C("3B4FA8"), C("2B3A8C"), C("1E2A6E"))
    for cor, v0, v1 in ((tons[0], 3.0, 5.3), (tons[1], 5.3, 7.0), (tons[2], 7.0, 9.6)):
        plano(q, "Ceu", cor, [[(-3.8, v0, 0), (3.8, v0, 0), (3.8, v1, 0), (-3.8, v1, 0)]], (0, 0, 1))
    lua = (-0.62, 6.72)
    q.aberta("Ceu", C("5468C4"), shape_figura, pos=(*lua, 0.04), rot=(0, 180, 0), pontos=roda(1.34, 20), alto=0.0, beira=False)
    q.aberta("Lua", C("FFF3C4"), shape_figura, pos=(*lua, 0.08), rot=(0, 180, 0), pontos=roda(0.98, 22), alto=0.0, beira=False, **NEON)
    for u, v, r in ((-0.34, 0.3, 0.2), (0.36, -0.12, 0.26), (-0.22, -0.42, 0.15)):
        q.aberta("Lua", C("F2DE9C"), shape_figura, pos=(lua[0] + u, lua[1] + v, 0.1), rot=(0, 180, 0), pontos=roda(r, 9), alto=0.0, beira=False, **NEON)
    for u, v, r in ((1.1, 7.4, 0.13), (0.95, 5.95, 0.1), (1.9, 6.6, 0.12), (-2.3, 7.5, 0.12), (-2.0, 5.7, 0.09), (0.45, 7.85, 0.09)):
        q.aberta("Lua", C("FFF3C4"), shape_figura, pos=(u, v, 0.06), rot=(0, 180, 0), pontos=estrela(r, 0.36, 4), alto=0.0, beira=False, **NEON)
    noite = C("141C4C")
    for u0, u1, v, bico in ((-3.6, -2.2, 5.0, 0.5), (-2.2, -1.1, 4.7, 0), (-1.1, 0.1, 5.0, 0.55), (0.1, 1.2, 4.75, 0), (1.2, 2.3, 5.15, 0.45), (2.3, 3.6, 4.8, 0)):
        pts = [(u0, 3.0, 0.12), (u1, 3.0, 0.12), (u1, v, 0.12)] + ([((u0 + u1) / 2, v + bico, 0.12)] if bico else []) + [(u0, v, 0.12)]
        plano(q, "Ceu", noite, [pts], (0, 0, 1))
    plano(q, "Lua", C("FFC74A"), [[(u, v, 0.14), (u + 0.2, v, 0.14), (u + 0.2, v + 0.24, 0.14), (u, v + 0.24, 0.14)] for u, v in ((-0.65, 4.62), (1.6, 4.72), (-1.75, 4.4))], (0, 0, 1), **NEON)


def pombo(m):
    """O comparsa: um pombo mascarado no peitoril, do lado de fora das barras, torcendo por quem está preso."""
    q = Q(m, POMBO, (0, -14, 0), label="Pombo")  # olha para -Z, para dentro da cela
    cinza, escuro = C("A9B6DE"), C("7484B8")
    q.sphere("Pombo", cinza, 1.0, pos=(0, 0.36, 0.02), rot=(24, 0, 0), scale=(0.3, 0.33, 0.4), segments=9, rings=6)
    q.dome("Pombo", C("E6EBFA"), 0.2, 0.09, pos=(0, 0.33, -0.27), rot=(-78, 0, 0), scale=(1, 1, 1.15), segments=8, rings=2)
    for s in (-1, 1):
        q.sphere("Pombo", escuro, 1.0, pos=(s * 0.27, 0.38, 0.08), rot=(28, 0, s * 8), scale=(0.07, 0.22, 0.33), segments=6, rings=4)
        q.prism("Pombo", LARANJA, [(-0.04, 0.05), (0.04, 0.05), (0.12, -0.17), (0.04, -0.11), (0.0, -0.2), (-0.04, -0.11), (-0.12, -0.17)], 0.05, (s * 0.13, 0.03, -0.14), plane="XZ")
    q.sphere("Pombo", cinza, 0.255, pos=(0, 0.79, -0.12), segments=10, rings=7)
    cc, ch = (0, 0.79, -0.12), (0.255, 0.255, 0.255)
    q.aberta("Pombo", TINTA, shape_casca, c=cc, h=ch, lados=[-96 + 32 * i for i in range(7)], altos=[lambda a: -13, lambda a: 25], fora=0.026, dobra=0.026)
    for s in (-1, 1):
        p, n = on_ball(cc, ch, (s * 0.42, 0.1, -1), 0.012)
        q.dome("Pombo", BRANCO, 0.085, 0.045, pos=p, rot=aim(n), segments=8, rings=2)
        p, n = on_ball(cc, ch, (s * 0.36, 0.06, -1), 0.048)
        q.dome("Pombo", TINTA, 0.042, 0.02, pos=p, rot=aim(n), segments=6, rings=1)
    q.limb("Pombo", LARANJA, (0, 0.72, -0.35), (0, 0.67, -0.5), 0.07, 0.02, segments=5, rings=1)
    # de costas (a cena do serrote é vista da rua) ele continua mascarado: a fita, o nó e as duas pontas
    q.aberta("Pombo", TINTA, shape_retalho, frente=[[on_ball(cc, ch, (math.sin(math.radians(a)), lat, -math.cos(math.radians(a))), 0.014)[0] for a in range(90, 271, 36)] for lat in (-0.06, 0.26)], para=(0, 0, 1))
    q.dome("Pombo", TINTA, 0.065, 0.06, pos=(0, 0.815, 0.14), rot=(90, 0, 0), segments=6, rings=1)
    for s in (-1, 1):
        q.prism("Pombo", TINTA, [(0, 0.03), (s * 0.24, -0.13), (s * 0.13, -0.24)], 0.03, (0, 0.81, 0.17), (-14, 0, 0), plane="XY")


def shape_x(bm, tam, larg, alto):
    """Dois riscos de giz cruzados, tortos, em cima de uma pedra (olham para +w)."""
    for a, b, meia, w in (((-tam, -tam * 0.86), (tam * 0.92, tam), larg, alto), ((-tam * 0.94, tam * 0.95), (tam, -tam * 0.9), larg * 1.12, alto + 0.006)):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        n = Vector((-d.y, d.x)) * meia / 2
        meio = (a + b) / 2 + n * 0.5
        volta = [a - n * 0.7, a + d * 0.06 - n * 1.2, meio - n * 1.1, b - d * 0.05 - n, b + n * 0.5, b - d * 0.1 + n * 1.15, meio + n * 0.9, a + n]
        f = bm.faces.new([bm.verts.new((p.x, p.y, w)) for p in volta])
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()


def ladrilho(q, label, fundo=0.3, x=True):
    """A lajota solta, de barro no meio da pedra azul: gorda, rachada num canto, com o X de giz de quem já estudou o lugar. Origem no meio, no nível do chão."""
    g = Q(q, (0, -fundo + 0.05, 0), (-90, 0, 0), label=label)
    meia = LADO / 2
    cantos = [(-meia, -meia), (meia, -meia), (meia, meia), (-meia, meia)]
    g.aberta(label, BARRO, shape_pedra, cantos=cantos, fundo=fundo, r=0.34, passos=3, liso=True, costas=True)
    if x:
        g.aberta(label, CREME, shape_x, (0.03, -0.02, fundo + 0.012), (0, 0, 4), tam=0.6, larg=0.2, alto=0.0)
    rachado = [(0.36, 1.0), (0.44, 0.76), (0.62, 0.7), (0.72, 0.46), (1.0, 0.36), (0.78, 0.55), (0.68, 0.79), (0.5, 0.84)]
    g.aberta(label, BARRO2, shape_plano, pontos=[[(u * meia, v * meia, fundo + 0.01) for u, v in rachado]], para=(0, 0, 1))


def piso(m):
    """O chão de lajes azuis em volta do ladrilho solto e o buraco de terra embaixo dele."""
    rng = random.Random(5)
    fora = DENTRO + 0.2
    q = Q(m, (0, -0.2, 0), (-90, 0, 0))  # u = x, v = -z, w = y
    lx, lz = LADRILHO[0], -LADRILHO[2]
    f = LADO / 2 + 0.1
    plano(q, "Piso", MASSA, [[(-fora, -fora, 0), (lx - f, -fora, 0), (lx - f, 6.95, 0), (-fora, 6.95, 0)], [(lx + f, -fora, 0), (fora, -fora, 0), (fora, 6.95, 0), (lx + f, 6.95, 0)],
                             [(lx - f, -fora, 0), (lx + f, -fora, 0), (lx + f, lz - f, 0), (lx - f, lz - f, 0)], [(lx - f, lz + f, 0), (lx + f, lz + f, 0), (lx + f, 6.95, 0), (lx - f, 6.95, 0)]], (0, 0, 1))
    tons = (C("6E79B0"), C("6E79B0"), C("7D88BE"), C("626CA2"))
    a, b = lx - f, lx + f
    trechos = [(-6.1, 6.1, -6.1, -3.9, 4), (-6.1, a, -3.9, lz - f, 3), (a, b, -3.9, lz - f, 1), (b, 6.1, -3.9, lz - f, 1), (-6.1, a, lz - f, lz + f, 3), (b, 6.1, lz - f, lz + f, 1),
               (-6.1, 6.1, lz + f, 3.6, 4), (-6.1, 6.1, 3.6, 6.0, 5)]
    pedras(q, "Piso", rng, trechos, fundo=0.17, folga=0.13, cores=tons, passos=1)
    # a soleira da porta, lisa e gasta
    bloco(Q(m), "Piso", PEDRA2, (2 * VAO[0] + 0.2, 0.34, 1.15), (0, -0.13, GRADE_Z), r=0.12)

    # o buraco: a beirada de terra fofa e as voltas que escurecem para baixo
    g = Q(m, LADRILHO, label="Buraco")

    def volta(r, y, torto=0.0, n=12):
        return [(r * (1 + torto * math.sin(3.1 * i)) * math.cos(2 * math.pi * (i + 0.5) / n), y, r * (1 + torto * math.sin(2.3 * i)) * math.sin(2 * math.pi * (i + 0.5) / n)) for i in range(n)]
    for cor, aneis in ((TERRA, [volta(1.78, -0.19), volta(1.12, -0.24, 0.05), volta(1.0, -0.7, 0.07)]), (TERRA2, [volta(1.0, -0.7, 0.07), volta(0.96, -1.5, 0.06)]),
                       (TERRA3, [volta(0.96, -1.5, 0.06), volta(0.86, -2.7, 0.04)])):
        g.aberta("Buraco", cor, shape_aneis, aneis=aneis, dentro=True)
    g.aberta("Buraco", C("1C100E"), shape_piso, pontos=volta(0.86, -2.7, 0.04))
    ladrilho(Q(m, LADRILHO, (0.0, 4, 1.2)), "Ladrilho")
    # a terra que escapa pela fresta: quem olha entende que ele está solto
    for x, z, r in ((-1.25, 0.72, 0.15), (0.62, 1.27, 0.13), (1.28, -0.86, 0.11)):
        Q(m, LADRILHO).dome("Piso", TERRA, r, r * 0.6, pos=(x, -0.02, z), segments=6, rings=1)


def colchao(q, label, cores, comp, larg, alto, cai=0.12, faixas=7):
    """Um colchão de listras, estufado entre uma e outra e afundado no meio, sem o fundo (que é o estrado). Origem no meio do fundo, o comprimento em Z."""
    r, a = alto * 0.42, larg / 2
    base = [(a - 0.02, 0.0), (a, alto - r), (a - r * 0.75, alto - 0.02), (0.0, alto + 0.03)]
    base = base + [(-u, v) for u, v in base[-2::-1]]

    def corte(z, e):
        t = z / (comp / 2)
        return [(u * e, v * (e if v > alto * 0.5 else 1) - cai * (1 - t * t) * v / alto, z) for u, v in base]
    passo = comp / faixas
    for i in range(faixas):
        z0, z1 = -comp / 2 + i * passo, -comp / 2 + (i + 1) * passo
        aneis = [corte(z0, 0.975), corte((z0 + z1) / 2, 1.025), corte(z1, 0.975)]
        if i == 0:
            aneis = [corte(z0, 0.8), corte(z0 + 0.12, 0.975)] + aneis[1:]
        if i == faixas - 1:
            aneis = aneis[:-1] + [corte(z1 - 0.12, 0.975), corte(z1, 0.8)]
        q.aberta(label, cores[i % len(cores)], shape_aneis, aneis=aneis, tampa0=i == 0, tampa1=i == faixas - 1)


def remendo(q, label, cor, w, h, pos, rot, linha=CREME, giro=0.0):
    """Um remendo costurado: o pano e os pontos da linha na beirada. Olha para o -Z do quadro dele."""
    g = Q(Q(q, pos, rot, label=label), (0, 0, 0), (0, 0, giro))
    g.aberta(label, cor, shape_figura, pontos=ret(w, h, 0.09, 1), alto=0.04)
    pontos = []
    for u, v, d in ((-w / 2, h * 0.22, 0), (-w / 2, -h * 0.22, 0), (w / 2, h * 0.22, 0), (w / 2, -h * 0.22, 0), (-w * 0.25, h / 2, 1), (w * 0.25, h / 2, 1)):
        a, b = (0.09, 0.025) if d == 0 else (0.025, 0.09)
        pontos.append([(u - a, v - b, -0.05), (u + a, v - b, -0.05), (u + a, v + b, -0.05), (u - a, v + b, -0.05)])
    g.aberta(label, linha, shape_plano, pontos=pontos, para=(0, 0, -1))


def beliche(m):
    """O beliche de ferro mostarda: colchão listrado, afundado e remendado, uma mola que já desistiu, travesseiro gordo e a escadinha."""
    q = Q(m, (0, 0, 0), label="Beliche")
    x0, x1, z0, z1 = -5.72, -3.02, -3.3, 3.9
    xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
    for x in (x0, x1):
        for z in (z0, z1):
            q.aberta("Beliche", MOSTARDA, k.shape_torno, pos=(x, 0, z), perfil=[(0.17, 0.05), (0.17, 7.55)], seg=9, topo=False)
            q.dome("Beliche", OURO, 0.27, 0.42, pos=(x, 7.5, z), segments=8, rings=2, base=True, **METAL)
    for z in (z0, z1):  # a cabeceira e os pés: duas travessas em cada andar
        for y0, y1 in ((1.75, 3.35), (5.75, 7.2)):
            q.cylinder("Beliche", MOSTARDA, x1 - x0, 0.12, (xm, y1, z), axis="X", segments=6)
            for x in (x0 + 0.9, x1 - 0.9):
                q.cylinder("Beliche", MOSTARDA2, y1 - y0, 0.08, (x, (y0 + y1) / 2, z), segments=4)
    listras = ((C("F7F3E6"), C("4FA3EE")), (C("F7F3E6"), C("F0705E")))
    for andar, (y, cores) in enumerate(zip((1.36, 5.36), listras)):
        bloco(q, "Beliche", MOSTARDA, (0.2, 0.46, z1 - z0 - 0.1), (x1, y + 0.12, zm), r=0.08)
        q.box("Beliche", MOSTARDA, (0.2, 0.46, z1 - z0 - 0.1), (x0, y + 0.12, zm))
        plano(q, "Beliche", cores[0], [[(x0, y + 0.1, z0 + 0.17), (x1, y + 0.1, z0 + 0.17), (x1, y + 0.1, z1 - 0.17), (x0, y + 0.1, z1 - 0.17)]], (0, -1, 0))  # o pano de baixo do colchão
        for i in range(5 * andar):  # as ripas do de cima, que quem está deitado embaixo passa a noite contando
            z = z0 + 0.8 + i * (z1 - z0 - 1.6) / 4
            for cantos, para in (([(-0.18, -0.06), (0.18, -0.06)], (0, -1, 0)), ([(-0.18, -0.06), (-0.18, 0.1)], (0, 0, -1))):
                plano(q, "Beliche", MOSTARDA, [[(x0, y + v, z + w) for w, v in cantos] + [(x1, y + v, z + w) for w, v in cantos[::-1]]], para)
        colchao(Q(q, (xm + 0.02, y + 0.1, zm)), "Beliche", cores, z1 - z0 - 0.35, x1 - x0 - 0.12, 0.8)
        fofo(q, "Beliche", BRANCO, (1.95, 0.66, 1.2), (xm, y + 1.08, z1 - 0.95), (-14, 6 - 14 * andar, 0), k=2.7, n=3 - andar)
    # os remendos da beirada, virados para a cela
    lado = x1 - 0.03
    remendo(q, "Beliche", C("FFC93D"), 0.86, 0.5, (lado, 1.86, 1.55), (0, -90, 0), giro=7)
    remendo(q, "Beliche", C("3DC2A6"), 0.9, 0.52, (lado, 5.86, -0.9), (0, -90, 0), giro=-8)
    remendo(q, "Beliche", C("F58AB0"), 0.7, 0.48, (lado, 5.88, 1.6), (0, -90, 0), giro=9)
    # a mola que pulou para fora do colchão de baixo, com um remendo desistindo dela
    voltas_, por = 3.4, 5
    n = int(voltas_ * por)
    mola = [(lado - 0.05 + 0.055 * i / por * 3.2, 1.9 + 0.17 * math.cos(2 * math.pi * i / por) - 0.05 * (i / por) ** 2, -0.55 + 0.17 * math.sin(2 * math.pi * i / por)) for i in range(n + 1)]
    q.sweep("Beliche", ACO, mola, 0.036, segments=3, **METAL)
    # o cobertor de listra dobrado nos pés
    fofo(q, "Beliche", C("E8553F"), (2.78, 0.36, 1.5), (xm + 0.04, 2.36, z0 + 1.05), (0, 3, 0), k=5, n=3)
    for z in (z0 + 0.72, z0 + 1.38):
        q.aberta("Beliche", C("FFC93D"), shape_figura, pos=(xm + 0.04, 2.545, z), rot=(90, 3, 0), pontos=ret(2.4, 0.17, 0.0), alto=0.006, beira=False)
    # a escadinha
    for y in (2.9, 3.75, 4.6):
        q.cylinder("Beliche", MOSTARDA2, 1.18, 0.085, (x1 + 0.24, y, z0 + 0.71), axis="Z", segments=6)
    for z in (z0 + 0.12, z0 + 1.3):
        q.tube("Beliche", MOSTARDA, [(x1 + 0.24, 2.4, z), (x1 + 0.24, 5.62, z), (x1 + 0.02, 5.9, z)], 0.1, segments=6, cap_rings=1)


def relogio(m):
    """O despertador do Sargento, pendurado na parede: 15 traços, os últimos 5 no vermelho, e os dois sinos que tocam quando acaba."""
    x, y, z = RELOGIO
    q = Q(m, (DENTRO - 0.02, y, z), (0, -90, 0), label="Relogio")  # u = z, v = y, w = para dentro da cela
    q.aberta("Relogio", VERMELHO, k.shape_torno, rot=(90, 0, 0), perfil=[(1.36, 0.0), (1.58, 0.06), (1.62, 0.22), (1.5, 0.36), (1.31, 0.32), (1.3, 0.24)], seg=20, topo=False)
    q.aberta("Relogio", C("FFF7E4"), shape_figura, pos=(0, 0, 0.24), rot=(0, 180, 0), pontos=roda(1.34, 20), alto=0.0, beira=False)
    # u para a direita: o ângulo corre a favor do relógio a partir do alto
    pt = lambda r, a, w: (r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), w)  # noqa: E731
    plano(q, "Relogio", C("FF8A73"), [[(0, 0, 0.252)] + [pt(1.29, a, 0.252) for a in range(240, 361, 15)]], (0, 0, 1))
    tracos = []
    for i in range(15):
        a = 24 * i
        r0, meia = (0.9, 0.085) if i % 5 == 0 else (1.06, 0.04)
        d, n = Vector(pt(1, a, 0)), Vector(pt(1, a + 90, 0))
        tracos.append([tuple(d * r + n * s * meia + Vector((0, 0, 0.262))) for r, s in ((r0, -1), (r0, 1), (1.22, 1), (1.22, -1))])
    plano(q, "Relogio", TINTA, tracos, (0, 0, 1))
    for s in (-1, 1):  # os sinos e os pezinhos
        g = Q(q, (s * 0.92, 1.62, 0.2), (0, 0, -s * 30))
        g.dome("Relogio", OURO, 0.52, 0.42, segments=11, rings=3, base=True, **METAL)
        g.sphere("Relogio", OURO2, 0.12, pos=(0, 0.45, 0), segments=6, rings=4, **METAL)
        q.limb("Relogio", OURO2, (s * 0.92, -1.2, 0.18), (s * 1.12, -1.6, 0.2), 0.13, 0.17, segments=6, rings=1, **METAL)
    q.limb("Relogio", ACO2, (0, 1.5, 0.2), (0, 2.0, 0.2), 0.06, segments=5, rings=1, **METAL)
    fofo(q, "Relogio", TINTA, (0.5, 0.24, 0.24), (0, 2.02, 0.2), k=3, n=2)
    # o ponteiro gordo
    p = Q(q, (0, 0, 0.0), label="Ponteiro")
    p.aberta("Ponteiro", TINTA, shape_figura, pos=(0, 0, 0.29), rot=(0, 180, 0), pontos=[(-0.09, -0.34), (0.09, -0.34), (0.075, 0.62), (0.2, 0.6), (0.0, 1.06), (-0.2, 0.6), (-0.075, 0.62)], alto=0.07)
    p.dome("Ponteiro", OURO, 0.17, 0.1, pos=(0, 0, 0.34), rot=(90, 0, 0), segments=10, rings=2, **METAL)


def placa(m):
    """A lousa pendurada embaixo do relógio: moldura de madeira, face lisa (quem escreve é o jogo) e o giz na beirada."""
    (x, y, z), (w, h) = PLACA
    q = Q(m, (x, y, z), (0, -90, 0), label="Lousa")
    q.aberta("Lousa", C("1F5A50"), shape_figura, rot=(0, 180, 0), pontos=ret(w, h), alto=0.0, beira=False)
    q = Q(m, (x, y, z), (0, -90, 0), label="Placa")
    q.loop("Placa", MADEIRA, [(a, b, -0.06) for a, b in ret(w + 0.12, h + 0.12, 0.12, 2)], 0.13, 0.17, normal=(0, 0, 1), segments=5, **WOOD)
    q.box("Placa", MADEIRA2, (w * 0.5, 0.09, 0.26), (0.1, -h / 2 - 0.12, 0.16), **WOOD)
    for a, cor, comp in ((-0.35, BRANCO, 0.4), (0.28, C("FFD23F"), 0.3)):
        q.cylinder("Placa", cor, comp, 0.05, (a, -h / 2 - 0.03, 0.2), axis="X", segments=6)
    for s in (-1, 1):  # o barbante e o prego
        q.sweep("Placa", CREME, [(s * w * 0.36, h / 2 + 0.1, -0.08), (0, h / 2 + 0.5, -0.1)], 0.028, segments=4, caps=False)
    q.sphere("Placa", ACO, 0.085, pos=(0, h / 2 + 0.52, -0.06), segments=6, rings=4, **METAL)


def arco2d(cx, cy, rx, ry, a0, a1, n):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def poster(m):
    """O pôster da Dona do Pastel, a galinha mais famosa da avenida: ela pisca, de lenço de bolinha, com o pastel do tamanho do mundo. A fita segura os
    cantos de cima; o de baixo enrolou e deixa ver o rombo que o papel tapa."""
    x, y, z = POSTER
    # o rombo na parede: a boca escura, irregular, e as lascas em volta
    f = Q(m, (x, y, DENTRO - 0.13), label="Rombo")
    boca = [(0.2, 0.3), (0.72, 0.42), (1.14, 0.05), (1.4, -0.62), (1.3, -1.25), (1.46, -1.78), (0.98, -2.02), (0.42, -1.9), (-0.1, -1.72), (-0.3, -1.0), (-0.2, -0.2)]
    f.aberta("Rombo", C("1A1230"), shape_figura, pontos=[(-u, v) for u, v in boca], alto=0.0, beira=False)
    q = Q(m, (x, y, z), (0, 0, 2.5), label="Poster")  # olha para -Z; quem olha tem o -X à direita
    w, h = 2.5, 3.4

    def folha(u, v):
        """u de -1 (a esquerda de quem olha) a 1; o canto de baixo, à direita, enrola."""
        e = max(0.0, (u - v) / 2 - 0.62) / 0.38  # 0 no papel liso, 1 na ponta
        d = Vector((1, -1)).normalized() * -0.62 * e * e
        return (-(u * w / 2 + d.x), v * h / 2 + d.y, -0.04 - 0.5 * math.sin(min(e, 1) * 1.9))
    us, vs = (-1, -0.3, 0.3, 0.55, 0.8, 1), (-1, -0.8, -0.55, -0.2, 1)
    papel = [[folha(u, v) for u in us] for v in vs]
    q.aberta("Poster", C("FFE7AE"), shape_retalho, frente=papel, para=(0, 0, -1))

    def costas(u, v):
        """O verso, um tico atrás do papel: ele acompanha a volta do canto."""
        p = Vector(folha(u, v))
        n = (p - Vector(folha(u - 0.02, v))).cross(Vector(folha(u, v + 0.02)) - p).normalized()
        return tuple(p - n * 0.02)
    q.aberta("Poster", C("F2F0E8"), shape_retalho, frente=[[costas(u, v) for u in us] for v in vs], para=(0, 0, 1))

    def fig(cor, pontos, camada, material=""):
        q.aberta("Poster", cor, shape_figura, pos=(0, 0, -0.045 - 0.007 * camada), pontos=[(-u, v) for u, v in pontos], alto=0.0, beira=False, material=material)
    # o sol atrás dela e o nome apagado na faixa de baixo
    fig(C("FF8E5A"), arco2d(0, 0.2, 1.04, 1.12, 0, 360, 18)[:-1], 1)
    for a in (-1, 1):
        fig(C("F6F3E8"), [(a * 1.12 - 0.26, 1.5 - 0.1 * a), (a * 1.12 + 0.2, 1.74 - 0.1 * a), (a * 1.12 + 0.28, 1.6 - 0.1 * a), (a * 1.12 - 0.18, 1.36 - 0.1 * a)], 6)
    # a crista espia por cima do lenço
    for u, v, r in ((-0.2, 1.24, 0.17), (0.04, 1.32, 0.2), (0.28, 1.22, 0.16)):
        fig(VERMELHO, [(u + r * math.cos(t * math.pi / 4), v + r * math.sin(t * math.pi / 4)) for t in range(8)], 2)
    # o corpo, a cabeça branca e o lenço de bolinha
    fig(BRANCO, arco2d(0, -0.62, 0.84, 0.62, 0, 180, 8), 2)
    fig(BRANCO, arco2d(0, 0.42, 0.66, 0.72, 0, 360, 16)[:-1], 3)
    fig(C("2F9FE0"), arco2d(0, 0.5, 0.74, 0.76, 12, 168, 10) + arco2d(0, 0.62, 0.62, 0.26, 180, 0, 6), 4)
    for u, v in ((-0.42, 0.9), (0.0, 1.08), (0.42, 0.9), (-0.2, 0.78), (0.22, 0.78)):
        fig(BRANCO, [(u + 0.07 * math.cos(t * math.pi / 3), v + 0.07 * math.sin(t * math.pi / 3)) for t in range(6)], 5)
    # o laço do lenço embaixo do queixo
    for s in (-1, 1):
        fig(C("2F9FE0"), [(0, -0.3), (s * 0.36, -0.16), (s * 0.4, -0.42)], 5)
    # o olho aberto de cílios, o que pisca, as bochechas e o bico pintado
    fig(TINTA, [(-0.27 + 0.12 * math.cos(t * math.pi / 5), 0.42 + 0.16 * math.sin(t * math.pi / 5)) for t in range(10)], 5)
    fig(BRANCO, [(-0.23 + 0.045 * math.cos(t * math.pi / 3), 0.49 + 0.05 * math.sin(t * math.pi / 3)) for t in range(6)], 6)
    for a, b in ((-0.36, 0.53), (-0.41, 0.44)):
        fig(TINTA, [(a, b), (a - 0.13, b + 0.09), (a + 0.02, b + 0.05)], 5)
    fig(TINTA, arco2d(0.28, 0.36, 0.17, 0.13, 175, 5, 5) + arco2d(0.28, 0.32, 0.15, 0.08, 5, 175, 5), 5)
    for s in (-1, 1):
        fig(C("FF9DB0"), [(s * 0.47 + 0.11 * math.cos(t * math.pi / 4), 0.16 + 0.08 * math.sin(t * math.pi / 4)) for t in range(8)], 5)
    fig(C("FFA41F"), [(-0.17, 0.22), (0.17, 0.22), (0.1, 0.02), (0.0, -0.08), (-0.1, 0.02)], 6)
    fig(C("D83A4E"), [(-0.15, 0.13), (0.15, 0.13), (0.09, 0.02), (0.0, -0.06), (-0.09, 0.02)], 7)
    # o pastel gigante, dourado e de beirada de garfo, na frente do peito
    pastel = arco2d(-0.02, -1.12, 0.94, 0.6, 180, 0, 10)
    fig(C("C9741C"), pastel[:1] + [(u * 1.0, v) for u, v in pastel[1:-1]] + pastel[-1:] + [(0.92, -1.3), (-0.96, -1.3)], 7)
    fig(C("F6B23C"), arco2d(-0.02, -1.14, 0.78, 0.46, 180, 0, 9), 8)
    fig(C("FFD66E"), arco2d(-0.2, -0.98, 0.3, 0.15, 180, 0, 5), 9)


def procurado(q, pos, bicho, giro=0.0):
    """Um retrato de PROCURA-SE: o papel amarelado, a cara mascarada e o carimbo."""
    g = Q(q, pos, (0, 180, giro))  # olha para +Z: quem olha tem o +X à direita, e o desenho é espelhado pelo giro
    g.aberta("Corredor", C("F2DDA6"), shape_figura, pontos=ret(1.9, 2.4, 0.06, 1), alto=0.04, beira=False)

    def fig(cor, pontos, camada):
        g.aberta("Corredor", cor, shape_figura, pos=(0, 0, -0.05 - 0.01 * camada), pontos=pontos, alto=0.0, beira=False)
    fig(MADEIRA2, [(-0.7, 0.86), (0.7, 0.86), (0.7, 1.06), (-0.7, 1.06)], 1)
    fig(MADEIRA2, [(-0.55, -1.02), (0.55, -1.02), (0.55, -0.88), (-0.55, -0.88)], 1)
    pelo = {"guaxinim": C("8D97BE"), "capivara": C("B9763E")}[bicho]
    if bicho == "guaxinim":
        for s in (-1, 1):
            fig(pelo, [(s * 0.62, 0.02), (s * 0.66, 0.7), (s * 0.12, 0.42)], 1)
        fig(pelo, arco2d(0, 0.0, 0.66, 0.5, 0, 360, 14)[:-1], 2)
    else:
        for s in (-1, 1):
            fig(pelo, arco2d(s * 0.42, 0.46, 0.16, 0.18, 0, 360, 8)[:-1], 1)
        fig(pelo, ret(1.02, 1.16, 0.34, 3), 2)
        fig(C("8E5528"), ret(0.7, 0.34, 0.16, 2), 3)
    fig(TINTA, arco2d(0, 0.12, 0.62 if bicho == "guaxinim" else 0.52, 0.17, 0, 360, 14)[:-1], 4)
    for s in (-1, 1):
        fig(BRANCO, arco2d(s * 0.24, 0.12, 0.11, 0.1, 0, 360, 8)[:-1], 5)
        fig(TINTA, arco2d(s * 0.24 + 0.03, 0.1, 0.05, 0.06, 0, 360, 6)[:-1], 6)
    if bicho == "guaxinim":
        fig(TINTA, arco2d(0, -0.2, 0.1, 0.07, 0, 360, 8)[:-1], 4)
    fig(VERMELHO, [(-0.62, -0.52), (0.62, -0.28), (0.66, -0.5), (-0.58, -0.74)], 7)


def corredor(m):
    """O corredor da delegacia: piso xadrez de vermelhão, parede pintada até o meio, como toda repartição, os PROCURA-SE bem em cima de quem devia estar
    procurando, o filtro de barro no banquinho e a tigela do Sargento."""
    q = Q(m, label="Corredor")
    lado, z0, z1 = DENTRO + 0.2, -6.75, -12.0
    # o piso xadrez: o vermelhão por cima do creme
    n, fundo = 8, round((z0 - FIM) / 1.75)
    dx, dz = 2 * lado / n, (FIM - z0) / fundo
    plano(q, "Corredor", C("FFE7C2"), [[(-lado, 0, z0), (lado, 0, z0), (lado, 0, FIM), (-lado, 0, FIM)]], (0, 1, 0))
    plano(q, "Corredor", C("D8604A"), [[(-lado + dx * i, 0.015, z0 + dz * j), (-lado + dx * (i + 1), 0.015, z0 + dz * j), (-lado + dx * (i + 1), 0.015, z0 + dz * (j + 1)), (-lado + dx * i, 0.015, z0 + dz * (j + 1))]
                                       for i in range(n) for j in range(fundo) if (i + j) % 2 == 0], (0, 1, 0))
    # as paredes: a tinta a óleo embaixo, o creme em cima, o friso e o rodapé de madeira (só a face de dentro, como o resto)
    meio = 3.7
    for a, b, para in (((-lado, z1), (lado, z1), (0, 0, 1)), ((-lado, z0), (-lado, FIM), (1, 0, 0)), ((lado, FIM), (lado, z0), (-1, 0, 0))):
        for cor, y0, y1, sai in ((C("2FA79B"), 0, meio, 0), (C("FFEFD0"), meio, ALTO + 0.1, 0), (C("1D7A72"), meio - 0.1, meio + 0.1, 0.02), (MADEIRA2, 0.0, 0.5, 0.02)):
            dx_, dz_ = para[0] * sai, para[2] * sai
            plano(q, "Corredor", cor, [[(a[0] + dx_, y0, a[1] + dz_), (b[0] + dx_, y0, b[1] + dz_), (b[0] + dx_, y1, b[1] + dz_), (a[0] + dx_, y1, a[1] + dz_)]], para)
    procurado(q, (-2.75, 5.75, z1), "guaxinim", 4)
    procurado(q, (2.6, 5.85, z1), "capivara", -5)
    # o filtro de barro no banquinho
    g = Q(q, (4.75, 0, -11.05))
    g.box("Corredor", MADEIRA, (1.35, 0.16, 1.25), (0, 1.42, 0), bevel=0.05, **WOOD)
    for x in (-0.5, 0.5):
        for z in (-0.42, 0.42):
            g.limb("Corredor", MADEIRA2, (x * 1.15, 0.0, z * 1.15), (x, 1.4, z), 0.1, segments=5, rings=1, **WOOD)
    g.aberta("Corredor", C("D9713D"), k.shape_torno, pos=(0, 1.5, 0), perfil=[(0.5, 0.0), (0.58, 0.1), (0.6, 0.85), (0.56, 0.95)], seg=12)
    g.aberta("Corredor", C("C25E2E"), k.shape_torno, pos=(0, 2.42, 0), perfil=[(0.64, 0.0), (0.66, 0.1), (0.6, 0.16)], seg=12)
    g.aberta("Corredor", C("D9713D"), k.shape_torno, pos=(0, 2.52, 0), perfil=[(0.58, 0.0), (0.6, 0.1), (0.58, 0.8), (0.64, 0.86), (0.62, 0.96), (0.26, 1.12)], seg=12)
    g.sphere("Corredor", C("C25E2E"), 0.15, pos=(0, 3.68, 0), segments=7, rings=4)
    g.limb("Corredor", ACO, (0, 1.78, 0.5), (0, 1.78, 0.86), 0.07, segments=5, rings=1, **METAL)
    g.limb("Corredor", C("2F7BE8"), (0, 1.8, 0.8), (0, 2.02, 0.8), 0.06, segments=5, rings=1)
    # a tigela com o osso
    g = Q(q, (-4.3, 0, -8.3))
    g.aberta("Corredor", C("2F7BE8"), k.shape_torno, perfil=[(0.72, 0.0), (0.56, 0.42), (0.46, 0.44), (0.4, 0.24)], seg=12, topo=False)
    g.aberta("Corredor", C("8A4B2A"), k.shape_torno, perfil=[(0.44, 0.3), (0.2, 0.42), (0.0, 0.46)], seg=9)
    g.limb("Corredor", CREME, (-0.26, 0.5, 0.05), (0.3, 0.6, -0.05), 0.085, segments=5, rings=1)
    for x, y, z in ((-0.3, 0.44, 0.13), (-0.34, 0.54, 0.0), (0.34, 0.54, 0.05), (0.36, 0.65, -0.1)):
        g.sphere("Corredor", CREME, 0.12, pos=(x, y, z), segments=6, rings=4)


def luminaria(m):
    x, y, z = LUZ
    q = Q(m, (x, y, z), label="Luminaria")
    q.sweep("Luminaria", TINTA, [(0, ALTO + 0.1 - y, 0), (0, 0.55, 0)], 0.045, segments=5, caps=False)
    q.lathe("Luminaria", C("1FA06A"), [(1.22, -0.12), (1.3, -0.1), (1.24, 0.06), (0.86, 0.26), (0.36, 0.42), (0.24, 0.66), (0.0, 0.7)], segments=15)
    g = Q(m, (x, y, z), label="Lampada")
    g.sphere("Lampada", C("FFE08A"), 0.34, pos=(0, -0.08, 0), scale=(1, 1.1, 1), segments=9, rings=5, **NEON)


def grade(m):
    """A porta de grade que sobe: barras gordas, três travessas com rebite e a fechadura dourada, que também está com sono."""
    vx, vy = VAO
    q = Q(m, (0, 0, GRADE_Z), label="Grade")
    xs = [-vx + 0.56 + (2 * vx - 1.12) * i / (BARROTES - 1) for i in range(BARROTES)]
    for x in xs:
        q.aberta("Grade", FERRO, k.shape_torno, pos=(x, 0, 0), perfil=[(0.19, 0.08), (0.19, vy - 0.04)], seg=8, base=True, topo=False, **METAL)
        q.aberta("Grade", FERRO2, k.shape_torno, pos=(x, 0.02, 0), perfil=[(0.22, 0.0), (0.28, 0.12), (0.2, 0.26)], seg=8, topo=False, **METAL)
    for y in (0.62, 3.55, 7.25):
        bloco(q, "Grade", FERRO2, (2 * vx - 0.12, 0.42, 0.32), (0, y, 0), r=0.1, material="Metal")
        for i, x in enumerate(xs):
            for s in (-1, 1):
                q.dome("Grade", ACO2, 0.115, 0.07, pos=(x, y, s * 0.15), rot=(s * 90, 0, 0), segments=5, rings=1, **METAL)
    # a fechadura: o olho fechado é o do cachorro que devia tomar conta dela
    g = Q(q, ((xs[-1] + xs[-2]) / 2 + 0.05, 3.55, 0.0))
    bloco(g, "Grade", OURO, (1.2, 1.36, 0.42), r=0.16, segments=2)
    for giro in (0, 180):  # a cara dos dois lados: um é a foto da cela, o outro a do corredor
        f = Q(g, (0, 0, 0), (0, giro, 0))
        f.aberta("Grade", TINTA, shape_figura, pos=(0, -0.2, -0.21), pontos=arco2d(0, 0.06, 0.15, 0.15, -50, 230, 8) + [(-0.17, -0.3), (0.17, -0.3)], alto=0.015, beira=False)
        for s in (-1, 1):
            f.tube("Grade", TINTA, [(s * 0.42, 0.3, -0.21), (s * 0.29, 0.21, -0.23), (s * 0.16, 0.28, -0.21)], [0.025, 0.05, 0.025], segments=4, cap_rings=1)


def teto(m):
    q = Q(m, label="Teto")
    lado = DENTRO + 0.2
    plano(q, "Teto", C("6A74AC"), [[(-lado, ALTO, lado), (lado, ALTO, lado), (lado, ALTO, -6.9), (-lado, ALTO, -6.9)]], (0, -1, 0))
    plano(q, "Teto", C("E9D3AC"), [[(-lado, ALTO, -6.9), (lado, ALTO, -6.9), (lado, ALTO, FIM), (-lado, ALTO, FIM)]], (0, -1, 0))
    for z in (-2.9, 2.2):
        bloco(q, "Teto", MADEIRA2, (2 * lado - 0.1, 0.62, 0.8), (0, ALTO - 0.12, z), r=0.14, material="Wood")


def cela():
    m = Peca("Cela", 9000, view=(-0.35, 0.3, -1.4))
    for label in ("Parede", "Teto", "Piso", "Ceu", "Lua", "Riscos", "Buraco", "Beliche", "Poster", "Rombo", "Relogio", "Placa", "Lousa", "Corredor", "Lampada", "Ladrilho", "Pombo"):
        m.separate(label)
    m.slide("Grade", (0, 1, 0), SOBE)
    for i, p in enumerate(BARRAS):
        m.spin(f"Barra{i + 1}", p, (0, 0, 1))
    m.spin("Ponteiro", RELOGIO, (1, 0, 0))
    m.spin("Luminaria", (LUZ[0], ALTO, LUZ[2]), (0, 0, 1))
    paredes(m)
    ceu(m)
    pombo(m)
    piso(m)
    teto(m)
    beliche(m)
    relogio(m)
    placa(m)
    poster(m)
    corredor(m)
    luminaria(m)
    grade(m)
    for i, (x, y, z) in enumerate(BARRAS):
        q = Q(m, (x, y, z), label=f"Barra{i + 1}")
        meia = 1.98 if i == 1 else 1.76  # a do meio vai até o alto do arco
        q.cylinder("Barra", FERRO, 2 * meia, 0.16, segments=8, **METAL)
        for v in (-1.6, meia - 0.1):
            q.aberta("Barra", FERRO2, k.shape_torno, pos=(0, v, 0), perfil=[(0.16, -0.12), (0.26, -0.08), (0.26, 0.08), (0.16, 0.12)], seg=8, topo=False, **METAL)
    return m


# ------------------------------------------------------------------------------------------------------------------------ o Sargento Bigode

PELAGEM, PELAGEM2, PELAGEM3 = C("E39A48"), C("C2752C"), C("FFE9C9")
FARDA, FARDA2 = C("2F62E0"), C("1C2C6B")
BIGODE = C("4A2718")
CAB = (0.14, 0.0, 0.0)  # a cabeça dorme um dedo para a direita dele: sobra lugar para a chave aparecer do outro lado
OLHO_C, OLHO_H = (0.43, 1.53, -1.44), (0.3, 0.29, 0.27)
OLHO_ABRE = -64  # graus em volta de +X que a pálpebra gira (para cima e para trás) até o olho ficar aberto e bravo
ORELHA_SOBE = 105  # graus em volta de +Z até a orelha ficar em pé: a E gira para +, a D para -


def de_costas(p):
    """Do quadro em que o bicho é desenhado (de cara para -Z) para o do modelo, de cara para +Z."""
    return (-p[0], p[1], -p[2])


JUNTAS_S = {  # rótulo: (o ponto da junta no quadro do desenho, o eixo no do modelo)
    "Corpo": ((0, 0.0, 0.3), (1, 0, 0)), "Cabeca": ((CAB[0], 1.05, -0.5), (1, 0, 0)),
    "OlhoE": ((CAB[0] - OLHO_C[0], OLHO_C[1], OLHO_C[2]), (1, 0, 0)), "OlhoD": ((CAB[0] + OLHO_C[0], OLHO_C[1], OLHO_C[2]), (1, 0, 0)),
    "OrelhaE": ((CAB[0] - 0.76, 1.86, -0.92), (0, 0, 1)), "OrelhaD": ((CAB[0] + 0.76, 1.86, -0.92), (0, 0, 1)),
    "Rabo": ((0, 1.0, 1.8), (0, 0, 1)), "Quepe": ((CAB[0], 2.02, -0.92), (0, 0, 1)), "Chave": ((-0.97, 1.34, -0.93), (0, 0, 1))}
JUNTAS = {label: (de_costas(p), eixo) for label, (p, eixo) in JUNTAS_S.items()}


def chave_grande(q, label, alto, leve=False, cor=OURO, material="Metal"):
    """A chave da cela: a argola em volta da estrela de xerife, a haste com anel e os dois dentes. Pendurada pelo alto da argola, com a frente para -Z."""
    r = alto * 0.225
    q.torus(label, cor, r, r * 0.27, pos=(0, -r * 1.1, 0), rot=(90, 0, 0), segments=10 if leve else 14, tube_segments=4 if leve else 6, material=material)
    if not leve:
        q.prism(label, cor, [(x, y) for x, y in estrela(r * 0.86, 0.5)], r * 0.3, (0, -r * 1.1, 0), plane="XY", material=material)
    else:
        q.prism(label, cor, [(x, y) for x, y in estrela(r * 0.86, 0.5)], r * 0.26, (0, -r * 1.1, 0), plane="XY", material=material)
    y0, y1 = -r * 2.1, -alto
    q.cylinder(label, cor, y0 - y1, r * 0.27, (0, (y0 + y1) / 2, 0), segments=6 if leve else 8, material=material)
    q.cylinder(label, cor, r * 0.34, r * 0.46, (0, y0 - r * 0.2, 0), segments=6 if leve else 8, material=material)
    for v, w in ((0.1, 0.95), (0.62, 0.72)):
        q.box(label, cor, (r * w, r * 0.36, r * 0.36), (r * (w / 2 + 0.1), y1 + r * (v + 0.18), 0), bevel=0 if leve else r * 0.07, material=material)


def shape_gomo(bm, c, h, lados, altos, fora):
    """O shape_casca sem a dobra da beirada: só o pedaço da casca do elipsoide."""
    linhas = []
    for f in altos:
        linhas.append([])
        for a in lados:
            lo, la = math.radians(a), math.radians(f(a))
            linhas[-1].append(bm.verts.new((c[0] + (h[0] + fora) * math.sin(lo) * math.cos(la), c[1] + (h[1] + fora) * math.sin(la), c[2] - (h[2] + fora) * math.cos(lo) * math.cos(la))))
    for a, b in zip(linhas, linhas[1:]):
        for i in range(len(lados) - 1):
            bm.faces.new((a[i + 1], a[i], b[i], b[i + 1]))


def meia_bola(ate, n):
    """O perfil de uma bola de raio 1 da ponta (o eixo) até `ate` graus dela: o resto fica enterrado em outra peça e não é desenhado."""
    return [(math.sin(math.radians(a)), math.cos(math.radians(a))) for a in (ate * (1 - i / n) for i in range(n))] + [(0.0, 1.0)]


def sargento():
    """Um pão de forma de buldogue, de farda, dormindo em cima das patas: a papada, a ruga do nariz, os dois dentes de baixo e o bigodão enrolado."""
    m = Peca("SargentoBigode", 4500, view=(0.5, 0.45, 1.4))
    for label, (p, eixo) in JUNTAS.items():
        m.spin(label, p, eixo)
    q = Q(m, (0, 0, 0), (0, 180, 0))  # daqui em diante ele olha para -Z

    # ---- o corpo: voltas de trás para a frente; a farda começa depois do bumbum
    def volta(z, a, meio, b, n=16):
        return [(a * math.cos(2 * math.pi * i / n), max(meio + b * math.sin(2 * math.pi * i / n), 0.03), z) for i in range(n)]
    pele = [volta(2.0, 0.34, 0.86, 0.3), volta(1.9, 0.62, 0.84, 0.58), volta(1.6, 0.92, 0.84, 0.8), volta(1.15, 1.06, 0.86, 0.88), volta(0.86, 1.08, 0.9, 0.92)]
    q.aberta("Corpo", PELAGEM, shape_aneis, aneis=pele, tampa0=True)
    q.aberta("Corpo", BRANCO, shape_aneis, aneis=[volta(0.9, 1.1, 0.9, 0.94), volta(0.82, 1.15, 0.92, 0.99), volta(0.68, 1.15, 0.93, 1.0), volta(0.62, 1.11, 0.94, 0.97)])
    q.aberta("Corpo", FARDA, shape_aneis, aneis=[volta(0.64, 1.1, 0.94, 0.97), volta(0.2, 1.13, 0.99, 1.02), volta(-0.3, 1.08, 1.04, 1.02), volta(-0.62, 0.94, 1.1, 0.9), volta(-0.86, 0.74, 1.14, 0.72)])
    # a coleira vermelha
    q.aberta("Corpo", VERMELHO, shape_aneis, aneis=[volta(-0.7, 0.86, 1.06, 0.76, 14), volta(-0.74, 0.96, 1.07, 0.85, 14), volta(-0.92, 0.93, 1.07, 0.82, 14), volta(-0.96, 0.78, 1.07, 0.69, 14)])  # o alto dela fica por dentro da cabeça
    for s in (-1, 1):
        # a coxa gorda e o pé de trás, com os dedos
        q.sphere("Corpo", PELAGEM, 1.0, pos=(s * 0.84, 0.56, 1.16), rot=(0, s * 8, 0), scale=(0.36, 0.56, 0.68), segments=10, rings=7)
        fofo(q, "Corpo", PELAGEM3, (0.46, 0.36, 0.86), (s * 0.95, 0.18, 0.62), (0, s * 8, 0), k=2.6, n=3)
        # a manga curta da farda, a pata da frente esticada e os dedos
        om, oh = (s * 0.86, 0.7, -0.42), (0.33, 0.5, 0.5)
        q.sphere("Corpo", FARDA, 1.0, pos=om, scale=oh, segments=10, rings=7)
        q.limb("Corpo", PELAGEM, (s * 0.8, 0.45, -0.42), (s * 0.79, 0.24, -1.6), 0.22, 0.22, segments=9, rings=1)
        for d, z in ((-0.17, -1.72), (0.0, -1.8), (0.17, -1.72)):
            q.dome("Corpo", PELAGEM3, 1.0, 1.0, pos=(s * 0.78 + d, 0.02, z), scale=(0.135, 0.28, 0.3), segments=8, rings=3)
        q.aberta("Corpo", PELAGEM3, shape_plano, pontos=[[(s * 0.78 + x, 0.022, z) for x, z in ((-0.3, -1.72), (-0.1, -2.08), (0.1, -2.08), (0.3, -1.72), (0.17, -1.43), (-0.17, -1.43))]], para=(0, -1, 0))  # a sola: ele pula
        # as três divisas de sargento, de ouro, na manga
        for j in range(3):
            fita = []
            for v in (0.0, 0.095):
                fita.append([])
                for u in (-0.25, 0.0, 0.25):
                    dy = 0.02 + 0.15 * j + v - abs(u) * 0.55
                    fita[-1].append((om[0] + s * (oh[0] + 0.02) * math.sqrt(max(0.0, 1 - (dy / oh[1]) ** 2 - (u / oh[2]) ** 2)), om[1] + dy, om[2] + u))
            q.aberta("Corpo", OURO, shape_retalho, frente=fita, para=(s, 0.2, 0))
    # o rabinho de toco
    q.tube("Rabo", PELAGEM, [(0, 0.94, 1.74), (0.0, 1.14, 1.96), (0.08, 1.38, 1.98)], [0.2, 0.19, 0.15], segments=8, cap_rings=2)

    # ---- a cabeça, apoiada nas patas
    h = Q(q, CAB, label="Cabeca")
    fofo(h, "Cabeca", PELAGEM, (1.76, 1.28, 1.4), (0, 1.42, -0.98), k=2.7, n=4, molda=lambda x, y, z: (x * (1 - 0.1 * (y / 0.64)), y, z))
    # a mancha em volta de um olho só: a máscara dele é de nascença
    h.dome("Cabeca", PELAGEM2, 0.44, 0.2, pos=(OLHO_C[0] + 0.02, 1.55, -1.42), rot=(-90, -14, 0), scale=(1, 1, 0.98), segments=14, rings=3)
    for s in (-1, 1):
        # a papada (chata atrás, onde encosta na cabeça)
        h.aberta("Cabeca", PELAGEM3, k.shape_torno, pos=(s * 0.44, 0.8, -1.52), rot=(-90, 0, 0), scale=(0.56, 0.5, 0.5), perfil=meia_bola(126, 5), seg=12, base=True)
    # o queixo e os dois dentes que sobram para fora
    fofo(h, "Cabeca", PELAGEM2, (0.92, 0.4, 0.8), (0, 0.42, -1.6), k=2.8, n=3)
    for s in (-1, 1):
        h.limb("Cabeca", BRANCO, (s * 0.25, 0.46, -1.98), (s * 0.27, 0.72, -2.06), 0.095, 0.035, segments=6, rings=1)
    # a língua que escapou de um lado: larga, mole, com o risco no meio
    g = Q(h, (0.5, 0.52, -2.05), (4, 0, 9))
    g.sphere("Cabeca", C("FF7F92"), 1.0, pos=(0, -0.03, 0), scale=(0.155, 0.235, 0.1), segments=9, rings=6)
    g.dome("Cabeca", C("E0566F"), 0.03, 0.02, pos=(0, -0.03, -0.092), rot=(-90, 0, 0), scale=(1, 1, 4.4), segments=6, rings=1)
    # a ruga gorda em cima do nariz e o nariz
    h.tube("Cabeca", PELAGEM2, [(-0.42, 1.3, -1.6), (-0.2, 1.36, -1.8), (0.0, 1.35, -1.85), (0.2, 1.36, -1.8), (0.42, 1.3, -1.6)], [0.07, 0.12, 0.13, 0.12, 0.07], segments=7, cap_rings=1)
    h.aberta("Cabeca", TINTA, k.shape_torno, pos=(0, 1.14, -1.92), rot=(-98, 0, 0), scale=(0.29, 0.18, 0.19), perfil=meia_bola(104, 4), seg=11)
    p, n = on_ball((0, 1.14, -1.92), (0.29, 0.19, 0.18), (-0.3, 0.75, -1), 0.0)
    h.dome("Cabeca", BRANCO, 0.065, 0.02, pos=p, rot=aim(n), scale=(1.5, 1, 0.8), segments=7, rings=1)
    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        c = (s * OLHO_C[0], OLHO_C[1], OLHO_C[2])
        # a linha onde as pálpebras se encontram: um sorriso virado para baixo
        linha = lambda a: -23 * math.cos(math.radians(a)) + 5  # noqa: E731
        lados = [-90 + 22.5 * i for i in range(9)]
        # o olho, que só aparece quando a pálpebra sobe: ele acorda bravo
        h.aberta("Cabeca", BRANCO, shape_gomo, c=c, h=OLHO_H, lados=lados, altos=[lambda a: linha(a) - 8, lambda a: 8, lambda a: 40, lambda a: 74], fora=0.0)
        d = (-s * 0.1, 0.07, -1)
        r = OLHO_H[0] * 0.56
        p, n = on_ball(c, OLHO_H, d, -0.04)  # rente à bola: a pálpebra fechada passa por cima dela sem encostar
        h.dome("Cabeca", TINTA, r, 0.056, pos=p, rot=aim(n), segments=12, rings=2)
        g, gn = on_ball(c, OLHO_H, (d[0] - 0.2, d[1] + 0.22, -1), 0.006)
        h.dome("Cabeca", BRANCO, 0.36 * r, 0.018, pos=g, rot=aim(gn), segments=6, rings=1)
        h.aberta("Cabeca", PELAGEM, shape_gomo, c=c, h=OLHO_H, lados=lados, altos=[lambda a: -88, lambda a: (linha(a) - 88) / 2, lambda a: linha(a) + 2], fora=0.03)
        g = Q(h, label=label)
        g.label = label
        palp = C("F6BE74") if s < 0 else C("DE9544")
        g.aberta(label, palp, shape_casca, c=c, h=OLHO_H, lados=lados, altos=[linha, lambda a: 14, lambda a: 50, lambda a: 88], fora=0.056, dobra=0.05)
        cilio = []
        for a in (-84, -56, -28, 0, 28, 56, 84):
            lo, la = math.radians(a), math.radians(linha(a) - 1)
            e = 0.06
            cilio.append((c[0] + (OLHO_H[0] + e) * math.sin(lo) * math.cos(la), c[1] + (OLHO_H[1] + e) * math.sin(la), c[2] - (OLHO_H[2] + e) * math.cos(lo) * math.cos(la)))
        g.tube(label, BIGODE, cilio, [0.016, 0.034, 0.044, 0.048, 0.044, 0.034, 0.016], segments=4, cap_rings=1)
        # a sobrancelha de quem manda, brava até dormindo
        pts, rs = curve([(s * 0.17, 1.76, -1.72), (s * 0.44, 1.9, -1.68), (s * 0.76, 1.86, -1.42)], [0.07, 0.11, 0.045], 2)
        h.tube("Cabeca", BIGODE, pts, rs, segments=7, cap_rings=1)
    # o bigodão: cada lado sai de baixo do nariz, deita em cima da papada e enrola na ponta
    for s in (-1, 1):
        pts, rs = curve([(s * 0.03, 0.98, -2.0), (s * 0.4, 0.86, -2.06), (s * 0.82, 0.82, -1.86), (s * 1.08, 1.02, -1.7), (s * 1.06, 1.3, -1.68), (s * 0.88, 1.34, -1.74)],
                        [0.13, 0.21, 0.17, 0.115, 0.075, 0.035], 3)
        h.tube("Cabeca", BIGODE, pts, rs, segments=8, cap_rings=1)

    # ---- as orelhas dobradas: por fora caramelo, por dentro rosa (só aparece quando levantam)
    for s, label in ((-1, "OrelhaE"), (1, "OrelhaD")):
        g = Q(h, (s * 0.76, 1.86, -0.92), (0, s * 22, s * -138))
        g.label = label
        g.sphere(label, PELAGEM2, 1.0, pos=(0, 0.3, 0), scale=(0.12, 0.4, 0.3), segments=10, rings=7)
        g.dome(label, C("F59A8E"), 0.2, 0.06, pos=(s * 0.085, 0.31, 0), rot=(0, 0, s * -90), scale=(1.4, 1, 1), segments=9, rings=2)

    # ---- o quepe, caído para um lado
    g = Q(h, (0.0, 2.02, -0.92), (-3, 0, -7))
    g.label = "Quepe"
    g.aberta("Quepe", FARDA2, k.shape_torno, perfil=[(0.68, -0.14), (0.7, 0.0), (0.69, 0.36)], seg=16, topo=False, scale=(1, 1, 0.96))
    g.aberta("Quepe", FARDA, k.shape_torno, pos=(0, 0.18, 0.0), rot=(8, 0, 0), perfil=[(0.7, -0.03), (0.84, 0.1), (0.94, 0.28), (0.88, 0.41), (0.0, 0.46)], seg=16, scale=(1, 1, 0.96))
    g.torus("Quepe", OURO, 0.715, 0.038, pos=(0, 0.17, 0), scale=(1, 1, 0.96), segments=16, tube_segments=3, **METAL)
    # a pala preta: a meia-lua que desce
    aba = [[(r * math.sin(math.radians(a)), y - 0.1 * (1 - math.cos(math.radians(a))), -r * 0.96 * math.cos(math.radians(a)) - e * math.cos(math.radians(a)) ** 2) for a in range(-72, 73, 18)]
           for r, y, e in ((0.68, 0.12, 0.0), (0.72, 0.07, 0.2), (0.74, -0.02, 0.36))]
    g.aberta("Quepe", TINTA, shape_retalho, frente=aba, para=(0, 1, -0.4), material="Metal")
    g.aberta("Quepe", C("10122A"), shape_retalho, frente=[[(x, y - (0.045 if i < 2 and 0 < j < len(linha) - 1 else 0.0), z) for j, (x, y, z) in enumerate(linha)] for i, linha in enumerate(aba)], para=(0, -1, 0.4))
    # o distintivo
    g = Q(g, (0, 0.42, -0.86), (14, 0, 0))
    g.prism("Quepe", OURO, estrela(0.27, 0.52), 0.1, (0, 0, 0), plane="XY", material="Metal")
    g.dome("Quepe", VERMELHO, 0.09, 0.06, pos=(0, 0, -0.05), rot=(-90, 0, 0), segments=8, rings=2)

    # ---- a chave da cela na coleira
    g = Q(q, JUNTAS_S["Chave"][0], (0, 14, -7))
    g.label = "Chave"
    chave_grande(g, "Chave", 0.86, leve=True)
    return m


# ----------------------------------------------------------------------------------------------------------------------------- as ferramentas

ANZOL = (0.0, -0.32, -4.7)  # a curva do anzol, onde a argola da chave engancha


def concha(q, cor, dentro, w=0.31, h=0.43, fundo=0.17, y=-0.83, n=12, material=""):
    """A concha da colher: funda, de beirada grossa, com o lado de comer virado para -Z."""
    def volta(e, z, d=0.0):
        # um dedo mais larga embaixo que em cima, como toda colher
        return [((w * e - d) * math.cos(2 * math.pi * i / n) * (1 - 0.1 * math.sin(2 * math.pi * i / n)), y + (h * e - d) * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    q.aberta("Corpo", cor, shape_aneis, aneis=[volta(0.42, fundo), volta(0.8, fundo * 0.66), volta(1.0, 0.0), volta(1.0, -0.05), volta(1.0, -0.055, 0.055)], tampa0=True, material=material)
    q.aberta("Corpo", dentro, shape_aneis, aneis=[volta(1.0, -0.055, 0.055), volta(0.74, 0.03), volta(0.36, fundo * 0.55)], tampa1=True, dentro=True, material=material)


def colher_pau():
    """A colher de pau da avó, que já mexeu muita panela: torta, com o esparadrapo na rachadura e a fitinha de lembrança amarrada no cabo."""
    m = Peca("ColherPau", 500, view=(-0.5, 0.25, -1.4))
    q = Q(m)
    concha(q, C("D79A58"), C("9C5F2E"), w=0.33, h=0.42, material="Wood")
    pts, rs = curve([(0.0, -0.5, 0.03), (0.03, -0.1, 0.0), (0.0, 0.3, -0.02), (-0.05, 0.62, 0.0)], [0.085, 0.09, 0.1, 0.125], 2)
    q.tube("Corpo", C("C98A4B"), pts, rs, segments=7, cap_rings=2, material="Wood")
    # o esparadrapo em cruz na rachadura, e a fitinha com duas pontas
    q.aberta("Corpo", C("FFE3C2"), k.shape_torno, pos=(0.028, -0.36, 0.005), rot=(0, 0, -4), perfil=[(0.1, -0.09), (0.115, -0.07), (0.115, 0.07), (0.1, 0.09)], seg=8, topo=False)
    q.torus("Corpo", VERMELHO, 0.105, 0.036, pos=(-0.012, 0.36, -0.018), segments=8, tube_segments=4)
    for x, y, g in ((-0.12, 0.2, -24), (0.07, 0.17, 18)):
        q.prism("Corpo", VERMELHO, [(-0.05, 0.15), (0.05, 0.15), (0.06, -0.14), (0.0, -0.07), (-0.06, -0.14)], 0.03, (x, y, -0.13), (6, 0, g), plane="XY")
    q.sphere("Corpo", VERMELHO, 0.06, pos=(-0.02, 0.34, -0.13), segments=6, rings=3)
    return m


def colher_ferro():
    """A de ferro, do bandejão da delegacia: amassada, com o cabo de borracha e a porca que alguém achou bonito pôr na ponta."""
    m = Peca("ColherFerro", 500, view=(-0.5, 0.25, -1.4))
    q = Q(m)
    concha(q, C("B4BFD6"), C("76829E"), w=0.31, h=0.43, material="Metal")
    pts, rs = curve([(0.0, -0.46, 0.03), (-0.02, -0.24, -0.02), (0.05, -0.02, 0.0), (0.0, 0.2, 0.0)], [0.07, 0.06, 0.06, 0.07], 2)
    q.tube("Corpo", C("9AA6BE"), pts, rs, segments=7, cap_rings=1, material="Metal")
    # a borracha azul, de anéis
    perfil = [(0.08, 0.02)]
    for i in range(3):
        y = 0.04 + 0.13 * i
        perfil += [(0.125, y + 0.02), (0.125, y + 0.09), (0.098, y + 0.12)]
    q.aberta("Corpo", C("2F7BE8"), k.shape_torno, perfil=perfil + [(0.06, 0.46)], seg=8)
    # a porca sextavada, com o furo, e os dois rebites no pescoço da concha
    g = Q(q, (0, 0.58, 0), (90, 0, 8))
    g.aberta("Corpo", OURO, shape_aneis, aneis=[[(r * math.cos(math.radians(60 * i + 30 * 0)), y, r * math.sin(math.radians(60 * i))) for i in range(6)] for r, y in ((0.09, 0.075), (0.17, 0.075), (0.17, -0.075), (0.09, -0.075))], material="Metal")
    g.aberta("Corpo", OURO2, shape_aneis, aneis=[[(0.09 * math.cos(math.radians(60 * i)), y, 0.09 * math.sin(math.radians(60 * i))) for i in range(6)] for y in (0.075, -0.075)], dentro=True, material="Metal")
    for y in (-0.36, -0.22):
        q.dome("Corpo", C("E8EDF8"), 0.045, 0.035, pos=(-0.005, y, -0.062), rot=(-90, 0, 0), segments=6, rings=1, material="Metal")
    return m


def colher_ouro():
    """A de ouro, da prataria do prefeito: o cabo torcido, a coroa na ponta e o rubi."""
    m = Peca("ColherOuro", 500, view=(-0.5, 0.25, -1.4))
    q = Q(m)
    concha(q, OURO, OURO2, w=0.32, h=0.43, material="Metal")
    # o cabo torcido: um quadrado de cantos macios que dá duas voltas até em cima
    n, passos = 6, 9
    aneis = []
    for i in range(passos + 1):
        t = i / passos
        y, r, a0 = -0.46 + 0.86 * t, 0.07 + 0.02 * math.sin(math.pi * t), 2.2 * math.pi * t
        aneis.append([(r * (1.28 if j % 2 == 0 else 0.86) * math.cos(a0 + math.pi * j / 3), y, r * (1.28 if j % 2 == 0 else 0.86) * math.sin(a0 + math.pi * j / 3)) for j in range(n)])
    q.aberta("Corpo", OURO, shape_aneis, aneis=aneis, material="Metal")
    q.aberta("Corpo", C("FFE27A"), k.shape_torno, pos=(0, 0.4, 0), perfil=[(0.07, -0.07), (0.14, -0.03), (0.14, 0.03), (0.07, 0.07)], seg=8, topo=False, material="Metal")
    q.aberta("Corpo", C("FFE27A"), k.shape_torno, pos=(0, -0.44, 0.01), perfil=[(0.07, -0.05), (0.115, -0.02), (0.115, 0.03), (0.07, 0.06)], seg=8, topo=False, material="Metal")
    # a coroa, com a bola de rubi dentro
    pontas, r0, r1 = 5, 0.1, 0.17
    base = [(r0 * math.cos(math.pi * j / pontas), 0.44, r0 * math.sin(math.pi * j / pontas)) for j in range(2 * pontas)]
    alto = [(r1 * (1.05 if j % 2 == 0 else 0.92) * math.cos(math.pi * j / pontas), 0.68 if j % 2 == 0 else 0.55, r1 * (1.05 if j % 2 == 0 else 0.92) * math.sin(math.pi * j / pontas)) for j in range(2 * pontas)]
    q.aberta("Corpo", OURO, shape_aneis, aneis=[base, alto], material="Metal")
    q.aberta("Corpo", OURO2, shape_aneis, aneis=[[(x * 0.8, y + 0.02, z * 0.8) for x, y, z in base], alto], dentro=True, material="Metal")
    q.sphere("Corpo", C("F0305A"), 0.115, pos=(0, 0.57, 0), segments=7, rings=5)
    q.dome("Corpo", C("FF9DB0"), 0.04, 0.02, pos=(-0.05, 0.63, -0.075), rot=aim(Vector((-0.45, 0.6, -0.7))), segments=6, rings=1)
    return m


def colher_diamante():
    """A de diamante, que fura o chão como se fosse pudim: tudo lapidado, com as cintas de ouro e o brilho na beirada."""
    m = Peca("ColherDiamante", 500, view=(-0.5, 0.25, -1.4))
    m.sharp = FACETA
    q = Q(m)
    cores = (C("7FE3F7"), C("A9EEFF"), C("58C8EC"), C("D2F8FF"))
    n = 10

    def volta(e, z, d=0.0, giro=0.0):
        return [((0.33 * e - d) * math.cos(2 * math.pi * (i + giro) / n), -0.83 + (0.45 * e - d) * math.sin(2 * math.pi * (i + giro) / n), z) for i in range(n)]
    lapida(q, "Corpo", cores, [volta(0.42, 0.2, giro=0.5), volta(0.8, 0.13), volta(1.0, 0.0, giro=0.5), volta(1.0, -0.06, giro=0.5), volta(1.0, -0.06, 0.07, giro=0.5)], (0, -0.83, 0.02), semente=5)
    q.aberta("Corpo", C("58C8EC"), shape_plano, pontos=[volta(0.42, 0.2, giro=0.5)], para=(0, 0, 1))
    dentro = [volta(1.0, -0.06, 0.07, giro=0.5), volta(0.62, 0.04), [(0, -0.83, 0.1)]]
    lapida(q, "Corpo", (C("58C8EC"), C("3FA9DA"), C("7FE3F7")), dentro, (0, -0.83, 1.6), semente=8)
    # o cabo: um cristal comprido de seis lados, apertado por duas cintas de ouro
    hexa = lambda r, y, g=0.0: [(r * math.cos(math.radians(60 * i + g)), y, r * math.sin(math.radians(60 * i + g))) for i in range(6)]  # noqa: E731
    lapida(q, "Corpo", cores, [hexa(0.07, -0.44), hexa(0.115, -0.12), hexa(0.085, 0.3)], (0, 0, 0), semente=2)
    lapida(q, "Corpo", cores, [hexa(0.09, 0.32), hexa(0.18, 0.46), hexa(0.12, 0.58), [(0, 0.68, 0)]], (0, 0.46, 0), semente=4)
    for y, r in ((-0.43, 0.125), (0.3, 0.13)):
        q.aberta("Corpo", OURO, k.shape_torno, pos=(0, y, 0.01 if y < 0 else 0), perfil=[(0.06, -0.06), (r, -0.035), (r, 0.035), (0.06, 0.06)], seg=8, topo=False, material="Metal")
    for p, r in (((-0.24, -0.6, -0.1), 0.13), ((0.13, 0.52, -0.2), 0.1)):
        q.aberta("Corpo", BRANCO, shape_figura, pos=p, pontos=estrela(r, 0.26, 4), alto=0.02, costas=True, material="Neon")
    return m


def shape_lamina(bm, pontos, meia):
    """Uma chapa em pé: o contorno (z, y), com as duas faces em x = -meia e +meia e a beirada."""
    a, b = [bm.verts.new((-meia, y, z)) for z, y in pontos], [bm.verts.new((meia, y, z)) for z, y in pontos]
    n = len(a)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], b[i], b[j], a[j]))
    bm.faces.new(a)
    bm.faces.new(b[::-1])


def serrote():
    """O serrote que veio dentro do bolo: os dentes graúdos, a lâmina com uma mossa e o cabo de madeira de fechar a mão, com glacê ainda grudado."""
    m = Peca("Serrote", 500, view=(-1.3, 0.35, -0.5))
    q = Q(m)
    z0, z1, dentes = -0.34, -2.34, 7
    topo, fundo = lambda z: 0.36 - 0.17 * (z0 - z) / (z0 - z1), lambda z: -0.14 + 0.1 * (z0 - z) / (z0 - z1)  # noqa: E731
    serra = []
    for i in range(dentes):
        za, zb = z0 - 0.06 + (z1 - z0 + 0.12) * i / dentes, z0 - 0.06 + (z1 - z0 + 0.12) * (i + 1) / dentes
        serra += [(za, fundo(za)), (za + (zb - za) * 0.62, fundo(za) - 0.2)]
    contorno = [(z0 + 0.08, topo(z0)), (z0 + 0.08, fundo(z0))] + serra + [(z1, fundo(z1) + 0.02), (z1, topo(z1) - 0.09), (z1 + 0.1, topo(z1))]
    q.add("Corpo", C("D3DAE8"), shape_lamina, material="Metal", pontos=contorno, meia=0.032)
    # o reforço das costas e a faixa clara do fio
    q.box("Corpo", C("8E9AB8"), (0.12, 0.12, 1.5), (0, 0.31, -1.12), rot=(-4.8, 0, 0), bevel=0.03, segments=1, material="Metal")
    # o cabo fechado: a empunhadura na origem, a volta por cima e por baixo, o miolo onde a lâmina entra
    alca = [(0, 0.3, 0.08), (0, 0.12, 0.03), (0, -0.1, 0.04), (0, -0.3, 0.14), (0, -0.38, 0.0), (0, -0.3, -0.24), (0, -0.05, -0.36), (0, 0.2, -0.34), (0, 0.38, -0.2), (0, 0.42, -0.02)]
    q.loop("Corpo", MADEIRA, alca, 0.095, 0.12, normal=(1, 0, 0), segments=7, material="Wood")
    q.box("Corpo", MADEIRA, (0.2, 0.62, 0.3), (0, 0.06, -0.42), rot=(-6, 0, 0), bevel=0.07, segments=1, material="Wood")
    for y in (0.2, -0.08):
        for s in (-1, 1):
            q.dome("Corpo", OURO, 0.062, 0.035, pos=(s * 0.1, y, -0.45), rot=(0, 0, -s * 90), segments=7, rings=1, material="Metal")
    # o resto do bolo: o glacê rosa que escorre na lâmina e a cereja
    for z, r, e in ((-0.72, 0.13, 1.5), (-0.95, 0.1, 1.1)):
        q.dome("Corpo", C("FF9CC4"), r, r * 0.8, pos=(0, topo(z) - 0.02, z), scale=(1.0, 1, e), segments=8, rings=2, base=True)
    q.sphere("Corpo", C("E8203F"), 0.085, pos=(0, 0.46, -0.72), segments=7, rings=5)
    return m


def vara_anzol():
    """A vara de pescar chave: cabo de vassoura e bambu, emendados na fita, e um cabide de arame que virou anzol."""
    m = Peca("VaraAnzol", 500, view=(-1.3, 0.35, -0.6))
    q = Q(m)
    q.cylinder("Corpo", C("3FB6E8"), 2.1, 0.125, (0, 0, -0.5), axis="Z", segments=8)
    q.aberta("Corpo", VERMELHO, k.shape_torno, pos=(0, 0, 0.5), rot=(90, 0, 0), perfil=[(0.12, -0.16), (0.165, -0.11), (0.165, 0.12), (0.11, 0.2)], seg=8)
    # o bambu, com os nós
    nos = [(-1.35, 0.115), (-2.4, 0.105), (-3.45, 0.092), (-4.42, 0.075)]
    perfil = []
    for (z, r), (z2, r2) in zip(nos, nos[1:]):
        perfil += [(r * 1.3, -z), (r * 0.94, -z + 0.08), (r2 * 0.94, -z2 - 0.08)]
    q.aberta("Corpo", C("E2C15A"), k.shape_torno, rot=(-90, 0, 0), perfil=perfil + [(nos[-1][1] * 1.3, -nos[-1][0]), (0.04, -nos[-1][0] + 0.06)], seg=6, topo=False)
    # a fita prateada da emenda, com a ponta solta
    q.aberta("Corpo", C("C9D1E4"), k.shape_torno, rot=(-90, 0, 0), perfil=[(0.12, 1.12), (0.165, 1.18), (0.155, 1.66), (0.11, 1.72)], seg=8, topo=False, material="Metal")
    q.box("Corpo", C("C9D1E4"), (0.035, 0.18, 0.22), (0.12, 0.18, -1.42), rot=(12, 0, -34), material="Metal")
    # o anzol: o arame enrolado na ponta e a curva que pega a argola
    y, z = ANZOL[1], ANZOL[2]
    volta = [(0, 0.05, -4.15), (0, 0.09, -4.44), (0, 0.0, -4.7), (0.0, -0.14, -4.88), (0, y + 0.02, -4.9), (0, y - 0.075, -4.79), (0, y - 0.065, z + 0.03), (0, y + 0.02, z + 0.13), (0, y + 0.16, z + 0.16)]
    q.tube("Corpo", C("AEB9D2"), volta, [0.048] * 8 + [0.015], segments=4, cap_rings=1, material="Metal")
    q.aberta("Corpo", C("AEB9D2"), k.shape_torno, rot=(-90, 0, 0), perfil=[(0.08, 4.04), (0.122, 4.08), (0.09, 4.14), (0.12, 4.2), (0.088, 4.26), (0.115, 4.32), (0.07, 4.36)], seg=6, topo=False, material="Metal")
    # a boia, para parecer pescaria de verdade
    q.sphere("Corpo", BRANCO, 0.135, pos=(0, -0.27, -3.75), segments=7, rings=4)
    q.dome("Corpo", VERMELHO, 0.145, 0.145, pos=(0, -0.265, -3.75), segments=7, rings=2)
    q.limb("Corpo", TINTA, (0, -0.13, -3.75), (0, 0.0, -3.75), 0.028, segments=4, rings=1)
    return m


def chave_delegacia():
    """A chave da cela, grande, de ouro, com a estrela de xerife dentro da argola: a mesma que o Sargento usa na coleira."""
    m = Peca("ChaveDelegacia", 500, view=(-0.5, 0.2, -1.4))
    chave_grande(Q(m), "Corpo", 1.45)
    return m


def shape_petala(bm, comp, larg, alto, n=6):
    """Uma pétala gordinha: a volta e um ponto estufado de cada lado (12 triângulos). Nasce na origem e cresce para +Y, de frente para -Z."""
    volta = [bm.verts.new((larg * math.sin(2 * math.pi * i / n + math.pi / n), comp * 0.55 - comp * 0.5 * math.cos(2 * math.pi * i / n + math.pi / n), 0)) for i in range(n)]
    a, b = bm.verts.new((0, comp * 0.58, -alto)), bm.verts.new((0, comp * 0.58, alto))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((volta[i], volta[j], b))
        bm.faces.new((volta[j], volta[i], a))


FLOR = 1.2  # a altura do miolo da flor


def tampa_flor():
    """O ladrilho de volta no lugar, como se nada tivesse acontecido, e a flor que garante que nada aconteceu. A máscara é que atrapalha."""
    m = Peca("TampaFlor", 400, view=(0.4, 0.6, 1.4))
    q = Q(m)
    ladrilho(q, "Corpo", x=False)
    q.dome("Corpo", TERRA, 0.4, 0.2, pos=(0.02, 0.05, 0.03), scale=(1.1, 1, 0.95), segments=10, rings=2)
    q.tube("Corpo", C("3FAE5A"), [(0, 0.15, 0.02), (0.07, 0.5, 0.0), (0.02, 0.84, 0.0), (0.0, FLOR - 0.02, 0.0)], [0.062, 0.055, 0.05, 0.05], segments=6, cap_rings=1)
    for s, y, g in ((-1, 0.42, 62), (1, 0.54, -52)):
        q.add("Corpo", C("5CCB6E"), shape_petala, lp.place((0.05, y, 0.0), (0, s * 14, g)), comp=0.52, larg=0.16, alto=0.05)
    g = Q(q, (0, FLOR, 0), (-8, 180, 0))  # a cara olha para +Z, um pouco para cima
    for i in range(8):
        g.add("Corpo", C("FF7FB0") if i % 2 else C("FFB3D2"), shape_petala, lp.place((0, 0, 0.02 if i % 2 else 0.05), (0, 0, 45 * i)), comp=0.58, larg=0.21, alto=0.06)
    g.dome("Corpo", C("FFD23F"), 0.27, 0.17, pos=(0, 0, -0.02), rot=(-90, 0, 0), segments=9, rings=3)
    g.dome("Corpo", C("3FAE5A"), 0.17, 0.09, pos=(0, 0, 0.06), rot=(90, 0, 0), segments=6, rings=1)
    cc, ch = (0, 0, -0.02), (0.27, 0.27, 0.17)
    linha = lambda a, lat, f: tuple(on_ball(cc, ch, (math.sin(math.radians(a)), lat, -max(math.cos(math.radians(a)), 0.02) * 0.9), f)[0])  # noqa: E731
    g.aberta("Corpo", TINTA, shape_retalho, frente=[[linha(a, lat * (1 - 0.35 * abs(a) / 80), 0.014) for a in range(-80, 81, 32)] for lat in (-0.12, 0.42)], para=(0, 0, -1))
    for s in (-1, 1):
        p, n = on_ball(cc, ch, (s * 0.42, 0.13, -0.9), 0.012)
        g.dome("Corpo", BRANCO, 0.066, 0.03, pos=p, rot=aim(n), segments=6, rings=1)
        p, n = on_ball(cc, ch, (s * 0.36, 0.1, -0.9), 0.036)
        g.dome("Corpo", TINTA, 0.03, 0.014, pos=p, rot=aim(n), segments=5, rings=1)
    # o sorriso de quem não viu nada
    g.aberta("Corpo", C("A8461F"), shape_retalho, frente=[[on_ball(cc, ch, (0.42 * u, -0.42 + 0.22 * u * u - d * (1 - u * u), -0.9), 0.012)[0] for u in (-1, -0.5, 0, 0.5, 1)] for d in (0.0, 0.16)], para=(0, 0, -1))
    return m


def build():
    return [cela(), sargento(), colher_pau(), colher_ferro(), colher_ouro(), colher_diamante(), serrote(), vara_anzol(), chave_delegacia(), tampa_flor()]


if __name__ == "__main__":
    lp.run(build)
