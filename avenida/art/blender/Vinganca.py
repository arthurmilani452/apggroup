"""A VINGANÇA: as três peças dela. Quem usa é o RevengeWorld (na tela de cada um); sem elas, o jogo monta as do Shared/MalaLook, nas mesmas medidas.

  CartazProcurado  o papel velho de "PROCURADO" pregado em três tábuas tortas, no portão de quem roubou. A origem é o meio das costas (encosta na
                   cerca), a frente é -Z. Rótulos: Madeira, Papel, Prego e Foto (uma face lisa e fosca: o retrato entra ali). As letras são do jogo.
  CarimboGigante   o carimbo que bate no malote. A origem é o meio da borracha (Sola), com o cabo para cima (+Y): na batida o jogo o deita. Rótulos:
                   Sola, Base (o jogo pinta na cor do carimbo da pessoa: madeira, ferro, ouro ou fogo), Virola, Cabo e Enfeite (a estrela de ouro).
  MarcaCarimbo     a marca que fica no portão depois da vingança: o selo de papel com o anel de tinta falhado. A origem é o meio das costas, a frente
                   é -Z. Rótulos: Papel, Prego e Tinta (o jogo pinta na cor do carimbo).

Rodar: python3 avenida/art/blender/build_all.py Vinganca"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402

from LojinhasKit import C  # noqa: E402
from Malas import METAL, OURO, OURO2, Peca, Q, estrela, ret, roda, shape_aneis, shape_figura  # noqa: E402

FOTO = (0.0, 0.26, 1.12)  # o meio (x, y) e o lado da face Foto: o mesmo lugar do retrato na folha do jogo (Config.RevengeLook.Gate.Pane)
FRENTE = (0.12, 0.1, -1.4)

MADEIRAS = (C("B07A44"), C("C4905A"), C("A56E3A"))
VEIO, NO = C("7C4C28"), C("6B4022")
PAPEL, PAPEL2, VERSO = C("F6E6C0"), C("D9BC82"), C("E2C48E")
SEPIA, RUGA = C("CFA672"), C("C9A66C")
PREGO, PREGO2 = C("C9D1E4"), C("8E9AB8")
BORRACHA, CABO, CABO2 = C("2B2D48"), C("A9683C"), C("6E3D20")
TINTA = C("B0703A")


def relevo(pontos, alto, chanfro):
    """As voltas de uma chapa solta da parede, com a beirada arredondada: o contorno no fundo, ele de novo perto da frente e, para dentro, a face."""
    cx = (max(x for x, _ in pontos) + min(x for x, _ in pontos)) / 2
    cy = (max(y for _, y in pontos) + min(y for _, y in pontos)) / 2
    w = max(x for x, _ in pontos) - min(x for x, _ in pontos)
    h = max(y for _, y in pontos) - min(y for _, y in pontos)
    dentro = [(cx + (x - cx) * (1 - 2 * chanfro / w), cy + (y - cy) * (1 - 2 * chanfro / h)) for x, y in pontos]
    return [[(x, y, 0.0) for x, y in pontos], [(x, y, chanfro - alto) for x, y in pontos], [(x, y, -alto) for x, y in dentro]]


def beirada(bm, pontos, alto, miolo):
    """Uma folha de que só a volta aparece (o resto está embaixo da outra): a face em tiras da borda até `miolo` do tamanho, e a grossura."""
    fora = [bm.verts.new((x, y, -alto)) for x, y in pontos]
    dentro = [bm.verts.new((x * miolo, y * miolo, -alto)) for x, y in pontos]
    fundo = [bm.verts.new((x, y, 0.0)) for x, y in pontos]
    for i in range(len(pontos)):
        j = (i + 1) % len(pontos)
        for quina in ((fora[i], fora[j], dentro[j], dentro[i]), (fundo[i], fundo[j], fora[j], fora[i])):
            bm.faces.new(quina)
    bm.normal_update()
    if bm.faces[:][0].normal.z > 0:
        for f in bm.faces:
            f.normal_flip()


def risco(q, cor, a, b, grosso, z, rotulo):
    """Um risco fino deitado na face, mais largo no meio (o veio da madeira, a ruga do papel)."""
    (ax, ay), (bx, by) = a, b
    n = math.hypot(bx - ax, by - ay)
    ux, uy = -(by - ay) / n * grosso / 2, (bx - ax) / n * grosso / 2
    mx, my = (ax + bx) / 2, (ay + by) / 2
    q.aberta(rotulo, cor, shape_figura, pos=(0, 0, z), pontos=[(ax, ay), (mx - ux, my - uy), (bx, by), (mx + ux, my + uy)], alto=0.004, beira=False)


def prego(q, x, y, z, giro=0):
    """O prego de cabeça grande, batido um pouco torto."""
    g = Q(q, (x, y, z), (-90 + giro, giro * 1.6, 0))
    g.lathe("Prego", PREGO2, [(0.07, -0.05), (0.075, 0.012)], segments=8, **METAL)
    g.lathe("Prego", PREGO, [(0.09, 0.008), (0.135, 0.022), (0.13, 0.05), (0.075, 0.082), (0.0, 0.092)], segments=10, **METAL)


# ------------------------------------------------------------------------------------------------------------------------------- o cartaz


def cartaz():
    m = Peca("CartazProcurado", 700, view=FRENTE)
    q = Q(m)
    # três tábuas em pé, cada uma de um tamanho, com a ponta gasta
    tabuas = (
        (-0.79, 0.03, 0.76, 2.9, 0.15, 1.1, ((-0.24, 1.2), (-0.17, -1.3)), None),
        (0.0, -0.03, 0.8, 3.02, 0.17, -0.5, ((0.22, 1.36), (0.26, 0.98)), None),
        (0.79, 0.05, 0.76, 2.86, 0.15, -1.4, ((0.2, 1.3), (0.23, -1.24)), (0.16, -1.2)),
    )
    for i, (x, y, w, h, alto, giro, veio, no) in enumerate(tabuas):
        g = Q(q, (x, y, 0), (0, 0, giro))
        canto = ret(w, h, 0.13, 2)
        if i == 2:  # a lasca na ponta de cima
            canto = [p for p in canto if not (p[0] > 0.05 and p[1] > h / 2 - 0.16)] + [(w / 2 - 0.02, h / 2 - 0.3), (0.2, h / 2 - 0.2), (0.12, h / 2 - 0.02)]
            canto.sort(key=lambda p: math.atan2(p[1] / h, p[0] / w))
        g.aberta("Madeira", MADEIRAS[i], shape_aneis, aneis=relevo(canto, alto, 0.045), tampa1=True)
        (vx, vy0), (vx2, vy1) = veio
        risco(g, VEIO, (vx, vy0), (vx2, vy1), 0.045, -alto, "Madeira")
        if no:
            g.aberta("Madeira", NO, shape_figura, pos=(no[0] - 0.36, no[1] - 0.02, -alto), pontos=roda(0.085, 8, oval=1.5), alto=0.005, beira=False)
    # em cima e embaixo do papel sobra madeira: as pontas dos veios da tábua do meio
    for y0, y1, x in ((-1.3, -1.48, -0.2), (-1.28, -1.44, 0.12), (1.3, 1.46, -0.16)):
        risco(q, VEIO, (x, y0), (x + 0.03, y1), 0.04, -0.17, "Madeira")

    # a folha de baixo, mais velha e torta
    velha = [(-1.02, -1.2), (-0.62, -1.3), (-0.2, -1.24), (0.24, -1.33), (0.66, -1.25), (1.0, -1.3), (1.03, -0.4), (0.99, 0.5), (1.02, 1.26), (0.3, 1.3), (-0.5, 1.27), (-1.0, 1.29), (-1.03, 0.4)]
    q.aberta("Papel", PAPEL2, beirada, pos=(0.05, -0.03, -0.17), rot=(0, 0, -2.4), pontos=velha, alto=0.026, miolo=0.58)

    # o papel: a beirada de baixo rasgada, os lados ondulados, e o canto da direita que enrolou
    dobra_a, dobra_b = (1.0, -0.88), (0.7, -1.2)  # (pequena: o "+50%" da folha do jogo passa do lado dela)
    folha = [(-0.98, -1.12), (-0.84, -1.22), (-0.7, -1.13), (-0.5, -1.25), (-0.32, -1.15), (-0.1, -1.24), (0.1, -1.14), (0.34, -1.23), dobra_b, dobra_a,
             (1.01, -0.2), (0.985, 0.5), (1.0, 1.2), (0.93, 1.285), (0.2, 1.3), (-0.5, 1.285), (-0.93, 1.3), (-1.0, 1.22), (-0.985, 0.4), (-1.0, -0.3), (-0.89, -0.36), (-1.0, -0.45)]
    q.aberta("Papel", PAPEL, shape_figura, pos=(0, 0, -0.196), pontos=folha, alto=0.034)

    def canto_enrolado(bm):
        """O verso do canto: sobe da dobra e cai para dentro, em duas voltas."""
        a, b = dobra_a, dobra_b
        nx, ny = b[1] - a[1], a[0] - b[0]
        n = math.hypot(nx, ny)
        nx, ny = nx / n, ny / n
        if nx > 0:
            nx, ny = -nx, -ny
        linhas = [(0.0, 0.0, 0.0), (0.035, 0.075, 0.07), (0.12, 0.095, 0.2), (0.19, 0.055, 0.34)]  # para dentro, para a frente e quanto a ponta afina
        for lado, fundo in ((1, 0.0), (-1, 0.016)):  # o direito e o avesso, com a grossura do papel no meio: de lado também se vê
            voltas = []
            for d, z, fino in linhas:
                voltas.append([bm.verts.new((p[0] + (o[0] - p[0]) * fino + nx * d, p[1] + (o[1] - p[1]) * fino + ny * d, fundo - 0.23 - z)) for p, o in ((a, b), (b, a))])
            for (p, r), (t, u) in zip(voltas, voltas[1:]):
                bm.faces.new((p, r, u, t)[::lado])
        bm.normal_update()

    q.aberta("Papel", VERSO, canto_enrolado)
    # as rugas em volta dos pregos e uma dobra velha atravessando
    for s in (-1, 1):
        for giro, r in ((262, 0.27), (300, 0.31), (342, 0.29)):  # (sempre para dentro da folha)
            t = math.radians(giro if s < 0 else 180 - giro)
            risco(q, RUGA, (s * 0.84 + 0.15 * math.cos(t), 1.16 + 0.15 * math.sin(t)), (s * 0.84 + r * math.cos(t), 1.16 + r * math.sin(t)), 0.022, -0.23, "Papel")
    # o lugar do retrato, liso e fosco
    x, y, lado = FOTO
    q.aberta("Foto", SEPIA, shape_figura, pos=(x, y, -0.23), pontos=ret(lado, lado), alto=0.012)
    prego(q, -0.84, 1.16, -0.225, 7)
    prego(q, 0.84, 1.15, -0.225, -9)
    return m


# ------------------------------------------------------------------------------------------------------------------------------- o carimbo


def carimbo():
    m = Peca("CarimboGigante", 900, view=(0.62, 0.42, -1.3))
    q = Q(m)

    def volta(dentro, y):
        """O contorno da base, `dentro` studs para dentro dela em toda a volta: assim os cantos encolhem por igual e a luz corre lisa neles."""
        w, d, r = 1.15 - dentro, 0.7 - dentro, 0.46 - dentro
        return [(x, y, z) for x, z in lp.rounded_outline([(-w, d), (w, d), (w, -d), (-w, -d)], r, 3)]

    # a borracha, molhada de tinta
    q.aberta("Sola", BORRACHA, shape_aneis, aneis=[volta(0.13, 0.0), volta(0.1, 0.19)], tampa0=True)
    # a base gordinha, em dois degraus macios
    q.aberta("Base", TINTA, shape_aneis, tampa0=False, tampa1=True, aneis=[volta(*v) for v in (
        (0.06, 0.17), (0.0, 0.25), (0.0, 0.48), (0.05, 0.6), (0.1, 0.64), (0.145, 0.652), (0.18, 0.694), (0.19, 0.814), (0.23, 0.874), (0.28, 0.896))])
    for s in (-1, 1):  # a estrela de ouro, na frente e atrás
        g = Q(q, (0, 0.385, -0.695 * s), (0, 0 if s > 0 else 180, 0))
        g.aberta("Enfeite", OURO, shape_figura, pontos=[(x, -y) for x, y in reversed([(px, -py) for px, py in estrela(0.17, 0.5)])], alto=0.045)
    # o anel de latão que prende o cabo
    q.lathe("Virola", OURO, [(0.4, 0.9), (0.43, 0.95), (0.42, 1.03), (0.3, 1.07)], segments=14, **METAL)
    # o cabo torneado: o pescoço, a volta escura e a bola de segurar
    q.lathe("Cabo", CABO, [(0.24, 1.04), (0.195, 1.2), (0.29, 1.47)], segments=14)
    q.lathe("Cabo", CABO2, [(0.29, 1.47), (0.335, 1.55), (0.29, 1.63)], segments=14)
    q.lathe("Cabo", CABO, [(0.29, 1.63), (0.23, 1.74), (0.33, 1.9), (0.46, 2.08), (0.5, 2.27), (0.44, 2.46), (0.27, 2.6), (0.0, 2.645)], segments=14)
    return m


# ------------------------------------------------------------------------------------------------------------------------------- a marca


def anel(bm, fora, dentro, n, falhas=(), z=0.0):
    """Um anel chato virado para -Z, sem os gomos em `falhas` (a tinta que não pegou)."""
    for i in range(n):
        if i in falhas:
            continue
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        vs = [bm.verts.new((r * math.cos(t), r * math.sin(t), z)) for r, t in ((fora, a), (fora, b), (dentro, b), (dentro, a))]
        f = bm.faces.new(vs)
        f.normal_update()
        if f.normal.z > 0:
            f.normal_flip()


def marca():
    m = Peca("MarcaCarimbo", 300, view=FRENTE)
    q = Q(m)
    n = 26  # o selo de beirada recortada
    selo = [((1.15 if i % 2 else 1.07) * math.cos(2 * math.pi * i / n), (1.15 if i % 2 else 1.07) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    q.aberta("Papel", PAPEL, shape_figura, pontos=selo, alto=0.07)
    q.aberta("Tinta", TINTA, anel, fora=1.0, dentro=0.87, n=26, falhas=(4, 17), z=-0.076)
    q.aberta("Tinta", TINTA, anel, fora=0.81, dentro=0.775, n=22, falhas=(2, 3, 12), z=-0.076)
    for s in (-1, 1):
        q.aberta("Tinta", TINTA, shape_figura, pos=(s * 0.0, s * -0.62, -0.07), pontos=estrela(0.12, 0.5), alto=0.006, beira=False)
    prego(q, 0.0, 0.98, -0.066, 6)
    return m


def build():
    return [cartaz(), carimbo(), marca()]


if __name__ == "__main__":
    lp.run(build)
