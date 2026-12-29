"""A obra do próximo nível da base (Shared/ScaffoldRules): o andaime de brinquedo que fica no alto do prédio e enche conforme o dinheiro chega perto do preço.

A origem é o meio do prédio, no alto dele; +Z é a praça e Y é para cima, como nos Predios. As mesmas peças servem os oito minérios: o jogo pinta o que é do
material (Tijolo e Claro) e a fita. No barraco elas encolhem inteiras.

  AndaimeBase      dez postes grossos com tampa redonda, os canos deitados, os X, o passadiço de tábua em volta, a carga de tijolo (Tijolo) à espera e o braço com a
                   polia, a corda e o balde. Os postes descem pela parede: ele fica abraçado no prédio, não voando
  AndaimeFileira   uma fileira de tijolos gordos, o anel inteiro (Tijolo, e um Claro aqui e ali). As fileiras são iguais: uma sim, outra não, vai virada de costas,
                   e aí as juntas desencontram, como em parede de verdade
  AndaimePalete    a mesma obra de perto, no quintal do dono, do lado da porta: o palete com seis camadas de tijolo (Tijolo1 a Tijolo6 e Claro1 a Claro6, que o
                   jogo mostra uma a uma) e a fita de presente em cima da pilha cheia. A origem é no chão, no meio dele
  AndaimeLaco      a obra pronta para inaugurar: a fita em volta da parede (Fita), o laço na frente (Fita, e o nó em FitaEscura) e as bandeirinhas nos dois postes da frente

As medidas (POSTE, ANEL, FILEIRA) são as do Shared/ScaffoldLook, que monta a mesma obra em peças simples (tests/obra_spec.luau confere).

Rodar: python3 avenida/art/blender/build_all.py Andaime"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import lowpoly as lp  # noqa: E402

C = lp.rgb
AMARELO, LARANJA, TABUA, TABUA2 = C(247, 190, 44), C(233, 116, 38), C(214, 158, 96), C(188, 128, 72)
CORDA, FERRO, BALDE, BRANCO = C(240, 224, 184), C(74, 80, 98), C(226, 58, 56), C(248, 246, 240)
PEDRA, CLARA = C(142, 148, 160), C(200, 205, 214)  # só para a foto: o jogo pinta com o Tone do minério que vem
FITA, FITA2 = C(228, 48, 62), C(168, 26, 46)

POSTE = (18.0, 16.2)  # o meio dos postes dos cantos (x, z)
PE, TOPO = -5.6, 13.2  # de onde até onde vai um poste
ANEL = (16.5, 14.5)  # a parede de tijolo por fora (x, z)
FUNDO = 2.2  # a grossura dela
FILEIRA = 1.8  # a altura de uma fileira: são seis
CAMADA = 0.62  # a altura de uma camada do palete
PASSADICO = -3.5  # onde se pisa: baixo, para a beirada dele não tapar a primeira fileira de quem olha da rua
VISTA = (0.55, 0.12, 1.3)


def novo(nome, limite, soltos=()):
    m = lp.Model(nome, limit=limite, view=VISTA, sharp=lp.ORGANIC_ANGLE)
    for rotulo in soltos:
        m.separate(rotulo)
    return m


def cano(m, a, b, r, lados=6, cor=AMARELO, rotulo="Tubo"):
    m.sweep(rotulo, cor, [a, b], r, segments=lados)


def base():
    m = novo("AndaimeBase", 3000, ("Tijolo", "Claro", "Listra"))
    X, Z = POSTE
    m.pivot()
    # os postes: a frente e o fundo com quatro, os lados com mais um no meio
    postes = [(x, s * Z) for s in (1, -1) for x in (-X, -6.4, 6.4, X)] + [(-X, 0), (X, 0)]
    for x, z in postes:
        m.sweep("Tubo", AMARELO, [(x, PE, z), (x, TOPO, z)], 0.42, segments=7)
        m.dome("Junta", LARANJA, 0.66, 0.58, pos=(x, TOPO - 0.05, z), segments=8, rings=2)
        # o braço que abraça a parede, embaixo
        dentro = (x, PE + 0.9, z - math.copysign(2.6, z)) if z else (x - math.copysign(3.0, x), PE + 0.9, z)
        cano(m, (x, PE + 0.9, z), dentro, 0.26, 5)
    # os canos deitados: embaixo do passadiço e no alto, a volta inteira
    for y, r in ((PASSADICO - 0.42, 0.32), (TOPO - 1.25, 0.32)):
        for s in (1, -1):
            cano(m, (-X - 0.9, y, s * (Z + 0.3)), (X + 0.9, y, s * (Z + 0.3)), r)
            cano(m, (s * (X + 0.3), y, -Z - 0.9), (s * (X + 0.3), y, Z + 0.9), r)
    # as abraçadeiras, onde o cano cruza o poste
    for x, z in postes:
        for y in (PASSADICO - 0.42, TOPO - 1.25):
            m.cylinder("Junta", LARANJA, 0.8, 0.62, pos=(x, y, z), segments=8)
    # os X: os dois vãos de fora da frente e do fundo, e um em cada lado
    y0, y1 = PASSADICO + 0.5, TOPO - 1.6
    for s in (1, -1):
        for a, b in ((-X, -6.4), (6.4, X)):
            cano(m, (a, y0, s * Z), (b, y1, s * Z), 0.24, 5)
            cano(m, (a, y1, s * Z), (b, y0, s * Z), 0.24, 5)
        cano(m, (s * X, y0, 0), (s * X, y1, Z), 0.24, 5)
        cano(m, (s * X, y1, 0), (s * X, y0, Z), 0.24, 5)
    # o passadiço: duas tábuas gordas de cada lado, com a ponta de fora aparecendo
    for s in (1, -1):
        for k, (z, dx, cor) in enumerate(((ANEL[1] + 0.75, 0.9, TABUA), (ANEL[1] + 2.15, -0.7, TABUA2))):
            m.box("Tabua", cor, (2 * X + 2.4, 0.46, 1.3), pos=(dx * s, PASSADICO, s * z), bevel=0.14)
        for k, (x, dz, cor) in enumerate(((ANEL[0] + 0.7, 0.6, TABUA2), (ANEL[0] + 2.05, -0.5, TABUA))):
            m.box("Tabua", cor, (1.25, 0.46, 2 * ANEL[1] - 0.4), pos=(s * x, PASSADICO - 0.02, dz * s), bevel=0.14)
    # o rodapé do passadiço, claro: de longe é a linha onde a obra começa
    for s in (1, -1):
        m.box("Faixa", BRANCO, (2 * X + 1.0, 0.85, 0.24), pos=(0, PASSADICO - 0.05, s * (ANEL[1] + 2.95)), bevel=0.07)
        m.box("Faixa", BRANCO, (0.24, 0.85, 2 * Z + 0.6), pos=(s * (ANEL[0] + 2.85), PASSADICO - 0.05, 0), bevel=0.07)
    # a carga de tijolo à espera, no passadiço da frente
    for x, y, cor, rotulo in ((-13.2, 0, PEDRA, "Tijolo"), (-10.6, 0, CLARA, "Claro"), (-12.0, 1, PEDRA, "Tijolo"), (-9.0, 0.0, PEDRA, "Tijolo")):
        m.box(rotulo, cor, (2.4, 1.0, 1.7), pos=(x, PASSADICO + 0.75 + y * 1.02, ANEL[1] + 1.45), rot=(0, 4 if y else -2, 0), bevel=0.18)
    # o braço do guincho: sai do poste da frente, à direita, com a polia, a corda e o balde
    px, pz, py = X + 4.3, Z + 1.0, TOPO + 1.3
    cano(m, (X, TOPO - 2.6, Z), (X, TOPO + 1.6, Z), 0.42, 7)
    cano(m, (X - 1.4, py + 0.1, Z - 0.3), (px + 0.5, py + 0.1, pz + 0.1), 0.32, 7)
    cano(m, (X, TOPO - 1.6, Z), (X + 2.7, py - 0.1, Z + 0.6), 0.22, 5)
    m.dome("Junta", LARANJA, 0.66, 0.58, pos=(X, TOPO + 1.55, Z), segments=8, rings=2)
    m.cylinder("Ferro", FERRO, 0.42, 0.95, pos=(px, py - 0.75, pz), axis="Z", segments=12, bevel=0.08)
    m.cylinder("Junta", LARANJA, 0.62, 0.34, pos=(px, py - 0.75, pz), axis="Z", segments=8)
    corda, balde = px + 0.92, -1.6
    m.sweep("Corda", CORDA, [(corda, py - 0.75, pz), (corda, balde + 2.5, pz)], 0.13, segments=5)
    m.sweep("Corda", CORDA, [(px - 0.92, py - 0.75, pz), (X + 0.5, 0.6, Z + 0.3)], 0.11, segments=4)
    arco = [(corda + 1.12 * math.cos(math.radians(a)), balde + 1.15 + 1.35 * math.sin(math.radians(a)), pz) for a in range(0, 181, 30)]
    m.sweep("Ferro", FERRO, arco, 0.11, segments=4)
    m.lathe("Balde", BALDE, [(0.86, -0.95), (1.24, 0.95), (1.36, 0.95), (1.36, 1.2), (1.08, 1.2), (0.98, 0.55), (0.0, 0.55)], pos=(corda, balde, pz), segments=12)
    m.lathe("Listra", BRANCO, [(1.06, -0.24), (1.17, 0.26)], pos=(corda, balde, pz), scale=(1.035, 1, 1.035), segments=12)
    return m


def fileira():
    m = novo("AndaimeFileira", 1600, ("Tijolo", "Claro"))
    X, Z = ANEL
    m.pivot()
    junta, h = 0.07, FILEIRA

    def tijolo(claro, x0, x1, z0, z1):
        m.box("Claro" if claro else "Tijolo", CLARA if claro else PEDRA, (x1 - x0 - junta, h - 0.02, z1 - z0 - junta), pos=((x0 + x1) / 2, h / 2, (z0 + z1) / 2), bevel=0.24)

    # a frente (+Z) de ponta a ponta com sete inteiros; o fundo começa com meio, e virado de costas as juntas dele desencontram das da frente
    n = 7
    w = 2 * X / n
    for i in range(n):
        tijolo(i in (1, 5), -X + i * w, -X + (i + 1) * w, Z - FUNDO, Z)
    cortes = [-X, -X + w / 2] + [-X + w / 2 + k * w for k in range(1, n)] + [X]
    for i, (a, b) in enumerate(zip(cortes, cortes[1:])):
        tijolo(i in (3,), a, b, -Z, -Z + FUNDO)
    # os lados, entre os dois: cinco de um lado e quatro com dois meios do outro
    fundo, frente = -Z + FUNDO, Z - FUNDO
    k = (frente - fundo) / 5
    for i in range(5):
        tijolo(i == 3, X - FUNDO, X, fundo + i * k, fundo + (i + 1) * k)
    cortes = [fundo, fundo + k / 2] + [fundo + k / 2 + j * k for j in range(1, 5)] + [frente]
    for i, (a, b) in enumerate(zip(cortes, cortes[1:])):
        tijolo(i == 2, -X, -X + FUNDO, a, b)
    return m


def laco():
    m = novo("AndaimeLaco", 1500, ("Fita", "FitaEscura"))
    X, Z = ANEL
    m.pivot()
    y, alto, sai = 5.2, 2.3, 0.16
    # a fita dá a volta na parede: quatro tiras finas, um tico para fora
    for s in (1, -1):
        m.box("Fita", FITA, (2 * X + 2 * sai, alto, 0.3), pos=(0, y, s * (Z + 0.02)), bevel=0.06)
        m.box("Fita", FITA, (0.3, alto, 2 * Z + 2 * sai), pos=(s * (X + 0.02), y, 0), bevel=0.06)
    # o laço: duas orelhas gordas, o nó e as duas pontas
    f, k = Z + 1.2, 1.75
    for s in (1, -1):
        m.torus("Fita", FITA, 1.55 * k, 0.64 * k, pos=(s * 2.55 * k, y + 0.8 * k, f), rot=(90, 0, s * 24), scale=(1.42, 1.25, 0.92), segments=14, tube_segments=7)
        ponta = [(0, 0), (1.5, 0), (2.7, -3.3), (1.75, -2.85), (0.8, -3.5)] if s > 0 else [(0, 0), (-0.8, -3.5), (-1.75, -2.85), (-2.7, -3.3), (-1.5, 0)]
        m.slab("Fita", FITA, [(u * k, v * k) for u, v in ponta], 0.55, pos=(s * 0.15, y - 0.1, f - 0.15), plane="XY", bevel=0.1, segments=1)
    m.sphere("FitaEscura", FITA2, 1.0 * k, pos=(0, y + 0.5, f + 0.3), scale=(1.05, 1.1, 0.85), segments=10, rings=7)
    # as bandeirinhas nos postes da frente
    for s in (1, -1):
        px, pz = s * POSTE[0], POSTE[1]
        alto_ = TOPO + (5.6 if s < 0 else 6.6)
        m.sweep("Mastro", BRANCO, [(px, TOPO + 0.2, pz), (px, alto_, pz)], 0.17, segments=6)
        m.sphere("FitaEscura", FITA2, 0.36, pos=(px, alto_, pz), segments=8, rings=5)
        onda = [(0.0, 0.0), (1.4, 0.18), (2.8, -0.1), (4.1, -0.95), (2.8, -1.75), (1.4, -2.05), (0.0, -2.2)]
        m.slab("Fita", FITA, [(u, v) for u, v in reversed(onda)], 0.26, pos=(px + 0.1, alto_ - 0.35, pz), plane="XY", bevel=0.07, segments=1)
    return m


def palete():
    m = novo("AndaimePalete", 2600, ["%s%d" % (r, k) for k in range(1, 7) for r in ("Tijolo", "Claro")] + ["Fita", "FitaEscura"])
    m.pivot()
    lado, chao, alto = 3.9, 0.62, CAMADA  # a pilha é quadrada: cada camada cruza a de baixo
    # o palete: três pés, e as tábuas em cima, com um vão entre elas
    for x in (-1.75, 0, 1.75):
        m.box("Tabua", TABUA2, (0.62, 0.34, 4.3), pos=(x, 0.17, 0))
    for k in range(5):
        m.box("Tabua", TABUA if k % 2 else C(226, 174, 112), (4.6, 0.28, 0.74), pos=(0, 0.34 + 0.14, -1.78 + k * 0.89), bevel=0.08)
    a, b = lado / 3, lado / 2
    for n in range(6):
        for i in range(3):
            for j in range(2):
                claro = (i * 2 + j + n * 2) % 6 == 1
                u, v = -lado / 2 + a * (i + 0.5), -lado / 2 + b * (j + 0.5)
                x, z, w, d = (u, v, a, b) if n % 2 else (v, u, b, a)
                m.box(("Claro%d" if claro else "Tijolo%d") % (n + 1), CLARA if claro else PEDRA, (w - 0.05, alto - 0.02, d - 0.05), pos=(x, chao + alto * (n + 0.5), z), bevel=0.11)
    # a fita de presente: sobe por um lado, passa por cima e desce pelo outro, nas duas direções, e o laço em cima
    topo, f = chao + 6 * alto, lado / 2 + 0.05
    for giro in (0, 90):
        m.box("Fita", FITA, (0.62, 0.14, 2 * f + 0.1), pos=(0, topo + 0.05, 0), rot=(0, giro, 0))
        for s in (1, -1):
            pos = (0, (topo + chao) / 2 + 0.05, s * f) if giro == 0 else (s * f, (topo + chao) / 2 + 0.05, 0)
            m.box("Fita", FITA, (0.62, topo - chao + 0.12, 0.14), pos=pos, rot=(0, giro, 0))
    for s in (1, -1):
        m.torus("Fita", FITA, 0.66, 0.27, pos=(s * 1.0, topo + 0.72, 0.1), rot=(90, 0, s * 26), scale=(1.42, 1.35, 0.9), segments=11, tube_segments=6)
        ponta = [(0, 0), (0.7, 0), (1.5, -1.35), (1.0, -1.2), (0.55, -1.6)] if s > 0 else [(0, 0), (-0.55, -1.6), (-1.0, -1.2), (-1.5, -1.35), (-0.7, 0)]
        m.slab("Fita", FITA, ponta, 0.2, pos=(s * 0.1, topo + 0.45, f + 0.02), rot=(6, 0, 0), plane="XY", bevel=0.05, segments=1)
        m.box("Fita", FITA, (0.6, 0.16, 1.9), pos=(s * 0.42, topo + 0.2, 1.05), rot=(0, s * 8, 0))
    m.sphere("FitaEscura", FITA2, 0.44, pos=(0, topo + 0.6, 0.12), scale=(1.05, 1.0, 1.0), segments=10, rings=6)
    return m


def build():
    return [base(), fileira(), palete(), laco()]


if __name__ == "__main__":
    lp.run(build)
