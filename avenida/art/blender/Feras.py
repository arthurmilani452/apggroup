"""As feras: os cinco visuais raros do cachorro da casa (Guardas da casa), que a pessoa troca por biscoito de ouro. O mesmo contrato dos cinco do Caes.py
(origem no chão, no meio das patas; focinho para -Z; E = esquerda DELE, -X; as mesmas juntas e os mesmos sentidos), e mais três rótulos.

  CaoCristal     atarracado e forte, azul-gelo: uma serra de cristais nas costas e um cacho deles na ponta do rabo, olho ciano aceso
  CaoAnjo        fofo, branco e creme, todo em cachos: asas de pena em camadas, auréola solta em cima da cabeça, cara de santo que apronta
  CaoDragao      o Bafo de Fogo: um cachorro de carvão e vinho com rachaduras de brasa, crina de fogo, asa de morcego pequena, e a língua de fora
  CaoCarneiro    o maior: lã de grafite, dois chifres de carneiro enormes, almofadas de armadura no peito e ponteiras de ouro
  CaoGalaxia     husky da noite: constelações pelo corpo, um anel de planeta em volta da barriga, rabo de cometa, e uma orelha dobrada; ele flutua
  BiscoitoOuro   o osso de biscoito que transforma: a origem no meio, deitado em X

  rótulo novo    o que é                                como mexe
  AsaE, AsaD     as asas, desenhadas DOBRADAS           abrem pelo eixo e pelo grau de PONTOS["asa"]["aberta"]; no chão, de barriga para cima, por ["chao"]
  Aro            a auréola (vai com a cabeça) e o anel  balança e gira no eixo de PONTOS["aro"]

Nas pedras cada face tem a sua sombra (Enfeite.duro); no pelo e na pena a sombra é lisa em qualquer ângulo (Enfeite.macio).

Rodar: python3 avenida/art/blender/build_all.py Feras"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Matrix, Vector  # noqa: E402

import Caes  # noqa: E402
from Bichinhos import aim, axes  # noqa: E402
from Caes import BOCA, BRANCO, LINGUA, OURO, PONTOS, TINTA, Cao, boca_fechada, calota, capuz, casco, deitada, em_pe, folha, frente, olho, pata, pele, pot, sobrancelha  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Peca, Q, voltas  # noqa: E402

LIMITE = 4000  # como desenhado; o que vai para o jogo, já sem o que ninguém vê, fica em até 3.900 (tests/test_feras.py)

# --------------------------------------------------------------------------------------------------------------------------- o pincel


def no_mundo(q, p):
    """O ponto do desenho no quadro do modelo (o Q pode estar girado)."""
    return tuple(q.at @ Vector(p))


def macio(q, pontos):
    (q.m if isinstance(q, Q) else q).macio([no_mundo(q, p) for p in pontos] if isinstance(q, Q) else pontos)


def gema(q, label, base, para, comp, r, cor, luz, giro=0.0, lados=6, torto=0.25, cintura=0.62, pe=0.7, material="Glass", acesas=(0, 2, 4)):
    """Um cristal lapidado, enterrado pela base: o corpo de vidro engorda até a cintura, de altura torta, e a ponta fecha fora do meio; as faces `acesas`
    da ponta são luz. Cada face com a sua sombra."""
    d = Vector(para).normalized()
    ax, _, dn = axes(tuple(d))
    b = Vector(base)

    def ponto(t, k, i):
        a = giro + 2 * math.pi * i / lados
        return tuple(b + d * comp * t + (ax * math.cos(a) + dn * math.sin(a)) * r * k)
    baixo = [ponto(-0.08, pe, i) for i in range(lados)]
    meio = [ponto(cintura + (0.09 if i % 2 else -0.05), 1.0, i) for i in range(lados)]
    bico = tuple(b + d * comp + ax * r * torto)
    pele(q, label, [baixo, meio], cor, material=material)
    pele(q, label, [meio], lambda i, k: (label, luz, "Neon") if k in acesas else (label, cor, material), pontas=(None, bico), centros=[tuple(b + d * comp * 0.3)])
    m = q.m if isinstance(q, Q) else q
    m.duro([no_mundo(q, p) for p in baixo + meio + [bico]])


def mecha(q, label, cor, pts, larg, gross, lado, n=6, ponta=0.35, liso=0, material=""):
    """Uma mecha de pelo, de raiz enterrada: segue a linha, chata para a direção `lado`, e fecha em bico. ponta: quanto o bico passa do último anel."""
    if liso:
        juntos = [(l, g) for l, g in zip(larg, gross)]
        linha, larg = curve(pts, [l for l, _ in juntos], liso)
        _, gross = curve(pts, [g for _, g in juntos], liso)
        pts = linha
    ps = [Vector(p) for p in pts]
    aneis = []
    for i, p in enumerate(ps):
        t = (ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]).normalized()
        w = Vector(lado)
        w = (w - t * w.dot(t)).normalized()
        f = t.cross(w)
        aneis.append([tuple(p + w * larg[i] * math.sin(a) + f * gross[i] * math.cos(a)) for a in (2 * math.pi * j / n for j in range(n))])
    fim = tuple(ps[-1] + (ps[-1] - ps[-2]).normalized() * ponta * (ps[-1] - ps[-2]).length)
    pele(q, label, aneis, cor, pontas=(None, fim), material=material)
    macio(q, [p for a in aneis for p in a] + [fim])


def peitoral(q, tree, cor, centro, fileiras, n=6):
    """A gola de pelo: fileiras de mechas em volta do pescoço, assentadas no corpo como telhas. fileiras: [(sobe, comprimento, gordura, [ângulos]), ...]; o
    ângulo 0 é o meio do peito e 90 o lado direito dele; `sobe` anda pelo pescoço para cima. As de trás deitam para o rabo."""
    c = Vector(centro)
    eixo = Vector((0, 0.72, -0.69))  # para onde o pescoço vai
    for sobe, comp, gordo, angs in fileiras:
        o = c + eixo * sobe
        for g in angs:
            a = math.radians(g)
            baixo = Vector((0, -0.69, -0.72))
            raio = Vector((math.sin(a), 0, 0)) + baixo * math.cos(a)
            p, nn, _, _ = tree.ray_cast(o + raio * 4, -raio)
            if nn.dot(raio) < 0:
                nn = -nn
            desce = (-eixo - nn * (-eixo).dot(nn)).normalized()  # pela pele abaixo
            k = comp * (0.8 + 0.2 * math.cos(a))
            b = p - nn * 0.09 - desce * 0.1
            pts = [b, p + desce * k * 0.42 + nn * 0.13, p + desce * k * 0.86 + nn * 0.16]
            lado = desce.cross(nn)
            mecha(q, "Corpo", cor, [tuple(v) for v in pts], [gordo * 0.8, gordo, gordo * 0.52], [0.1, 0.12, 0.06], tuple(lado), n=n, ponta=0.62)


def argola(q, label, x, y, z, r, g=0.07, n=12, cor=OURO, material="Metal"):
    """A argola de ouro na pata: só o lado de fora (o de dentro encosta na perna)."""
    pele(q, label, [deitada(y + dy, r + dr, r + dr, r + dr, z=z, x=x, n=n) for dy, dr in ((-g, -0.02), (-g * 0.45, g * 0.75), (g * 0.45, g * 0.75), (g, -0.02))], cor, material=material)


def garras(q, label, cor, x, z, na_frente, larg, comp=0.2, r=0.07, y=0.1, n=5, quantas=3):
    """As unhas: cones abertos por trás, deitados para a frente e para baixo."""
    for i in range(quantas):
        u = (2 * i / (quantas - 1) - 1) if quantas > 1 else 0.0
        a = math.radians(u * 26)
        b = Vector((x + u * larg, y, z - na_frente * (1 - 0.2 * abs(u))))
        d = Vector((math.sin(a), -0.32, -math.cos(a))).normalized()
        ax, _, dn = axes(tuple(d))
        aneis = [[tuple(b + d * comp * t + (ax * math.cos(v) + dn * math.sin(v)) * r * k) for v in (2 * math.pi * j / n for j in range(n))] for t, k in ((-0.25, 0.9), (0.4, 0.8))]
        pele(q, label, aneis, cor, pontas=(None, tuple(b + d * comp)))
        macio(q, [p for v in aneis for p in v])


def em_cima(tree, x, z, fora=-0.05):
    """O ponto das costas (ou do alto da cabeça) em (x, z), visto de cima."""
    p, n, _, _ = tree.ray_cast(Vector((x, 9, z)), Vector((0, -1, 0)))
    return tuple(p + n * fora)


def nariz(q, y, z, larg=0.19, cor=TINTA, seg=9, rings=5, luz=BRANCO):
    q.sphere("Cabeca", cor, 1.0, pos=(0, y, z), rot=(-14, 0, 0), scale=(larg, larg * 0.72, larg * 0.66), segments=seg, rings=rings)
    q.dome("Cabeca", luz, larg * 0.27, larg * 0.1, pos=(-larg * 0.32, y + larg * 0.5, z - larg * 0.4), rot=aim((-0.3, 0.75, -0.7)), scale=(1.5, 1, 0.8), segments=6, rings=1)


def cacho(q, label, cor, p, r, para=(0, 0, -1), alto=1.0, seg=7, rings=2):
    """Um cacho redondo: meia bola aberta por baixo, com a sombra lisa, virada para `para`."""
    d = Vector(para).normalized()
    ax, _, dn = axes(tuple(d))
    b = Vector(p)
    aneis = []
    for j in range(rings):
        a = math.pi / 2 * (j - 0.35) / rings
        aneis.append([tuple(b + d * r * alto * math.sin(a) + (ax * math.cos(v) + dn * math.sin(v)) * r * math.cos(a)) for v in (2 * math.pi * (i + 0.5 * (j % 2)) / seg for i in range(seg))])
    topo = tuple(b + d * r * alto)
    pele(q, label, aneis, cor, pontas=(None, topo))
    macio(q, [p for v in aneis for p in v] + [topo])


def pena(q, label, a, b, larg, gross, cor, ponta, normal, sobe=0.05, corte=1, forma=((0.0, 0.5), (0.6, 1.0), (0.85, 0.86))):
    """Uma pena gorda de a até b, de ponta redonda: quatro lados com a sombra lisa. normal: para onde a face de cima olha; corte: a faixa em que a cor
    da ponta começa."""
    a, b = Vector(a), Vector(b)
    t = (b - a).normalized()
    f = Vector(normal)
    f = (f - t * f.dot(t)).normalized()
    w = t.cross(f)
    aneis = []
    for u, k in forma:
        p = a.lerp(b, u) + f * sobe * math.sin(math.pi * u)
        aneis.append([tuple(p + w * larg * k), tuple(p + f * gross * k), tuple(p - w * larg * k), tuple(p - f * gross * k)])
    pele(q, label, aneis, lambda i, k: ponta if i >= corte else cor, pontas=(None, tuple(b)))
    macio(q, [p for v in aneis for p in v] + [tuple(b)])


def asa_abre(nome, dobra, abre, chao):
    """Guarda em PONTOS como cada asa sai da dobrada (como está desenhada) para a aberta e para a do chão: o eixo e os graus. As três são matrizes de
    giro da asa DIREITA; a esquerda é o espelho."""
    out = {}
    for quem, alvo in (("aberta", abre), ("chao", chao)):
        eixo, graus = (alvo @ dobra.inverted()).to_quaternion().to_axis_angle()
        e = tuple(round(v, 4) for v in eixo)
        g = round(math.degrees(graus), 2)
        out[quem] = {"AsaD": (e, g), "AsaE": ((e[0], -e[1], -e[2]), g)}
    PONTOS[nome]["asa"] = out


def giro(x=0.0, y=0.0, z=0.0):
    """Primeiro z, depois x, depois y (graus)."""
    return (Matrix.Rotation(math.radians(y), 3, "Y") @ Matrix.Rotation(math.radians(x), 3, "X") @ Matrix.Rotation(math.radians(z), 3, "Z"))


# -------------------------------------------------------------------------------------------------------------------------- 1. o Cristal

GELO, NEVE, ANIL, VIDRO, CIANO = C("8CC3F2"), C("E6F3FF"), C("2C5BD0"), C("2A93EE"), C("3FDDFF")


def cao_cristal():
    """O durão do gelo: baixo e largo, peito de pedra, a serra de cristais nas costas e a maça de cristal no rabo. Sorri de lado porque sabe que é bonito."""
    nome = "CaoCristal"
    m = Cao(nome, LIMITE, view=(-1.0, 0.35, -1.3))
    q = Q(m)
    m.junta("Corpo", (0, 1.02, 0.0))
    corpo = [em_pe(1.24, 1.16, 0.24, 0.2, 0.18), em_pe(1.22, 1.02, 0.54, 0.44, 0.42), em_pe(1.15, 0.62, 0.74, 0.56, 0.56), em_pe(1.12, 0.1, 0.8, 0.57, 0.6), em_pe(1.16, -0.36, 0.95, 0.66, 0.68, 6),
             em_pe(1.26, -0.74, 1.0, 0.68, 0.74, 16), em_pe(1.46, -0.98, 0.84, 0.58, 0.64, 38), em_pe(1.68, -1.08, 0.68, 0.5, 0.54, 58), em_pe(1.84, -1.1, 0.56, 0.45, 0.47, 76)]
    pele(q, "Corpo", corpo, lambda i, k: NEVE if k in (0, 13) or (k in (1, 12) and i >= 4) or (k in (2, 11) and i >= 5) else GELO, pontas=((0, 1.25, 1.24), None))
    peito = casco(m, "Corpo")
    peitoral(q, peito, NEVE, (0, 1.42, -0.78), ((0.0, 0.62, 0.25, (-112, -76, -38, 0, 38, 76, 112)), (0.24, 0.52, 0.22, (-94, -57, -19, 19, 57, 94))))
    # a serra de cristais: a fileira do meio e as duas dos lados
    for i, (z, comp, r) in enumerate(((-0.62, 0.95, 0.18), (-0.26, 1.35, 0.225), (0.14, 1.62, 0.25), (0.54, 1.26, 0.215), (0.88, 0.8, 0.16))):
        gema(q, "Corpo", em_cima(peito, 0, z), (0, 1, 0.42 + 0.3 * z), comp, r, VIDRO, CIANO, giro=0.3 + i)
    for s in (-1, 1):
        for i, (z, comp, r, abre) in enumerate(((-0.5, 1.42, 0.21, 1.5), (-0.08, 1.14, 0.19, 1.0), (0.32, 0.94, 0.17, 0.85), (0.7, 0.62, 0.135, 0.8))):
            gema(q, "Corpo", em_cima(peito, s * (0.6 if i == 0 else 0.46), z), (s * abre, 1, 0.38 + 0.3 * z), comp, r, VIDRO, CIANO, giro=i)
    # a pedra do peito, pendurada por baixo da gola
    m.junta("Solto", (0, 1.5, -1.46))
    # as patas de urso: bota azul, argola de ouro e unha de cristal
    fp = [(0.0, 0.33, 0.43, 0.26), (0.1, 0.4, 0.51, 0.32), (0.27, 0.37, 0.42, 0.32), (0.43, 0.31, 0.31, 0.31), (0.72, 0.38, 0.38, 0.4), (1.08, 0.33, 0.33, 0.35)]
    tp = [(0.0, 0.32, 0.42, 0.25), (0.1, 0.39, 0.49, 0.31), (0.27, 0.36, 0.4, 0.31), (0.43, 0.31, 0.31, 0.31), (0.72, 0.43, 0.45, 0.47), (1.08, 0.34, 0.36, 0.38)]
    for s, lado in ((-1, "E"), (1, "D")):
        for parte, x, z, perfil, dx, dz in (("PataF", 0.64, -0.64, fp, -0.04, 0.08), ("PataT", 0.56, 0.72, tp, -0.05, -0.04)):
            r = parte + lado
            m.junta(r, (s * x, 0.98, z + dz))
            pata(q, m, r, s * x, z, perfil, GELO, meia=3, meia_cor=ANIL, dx=s * dx, dz=dz, n=10)
            argola(q, r, s * (x + dx * 0.4), 0.45, z + dz * 0.4, 0.32)
            garras(q, r, GELO, s * x, z, 0.44, 0.235, comp=0.22, r=0.078)
    # o rabo grosso, com o cacho de cristais na ponta
    m.junta("Rabo", (0, 1.34, 1.06), (0, 1, 0))
    linha, rs = curve([(0, 1.26, 1.0), (0, 1.48, 1.4), (0, 1.88, 1.62), (0, 2.26, 1.56)], [0.22, 0.28, 0.29, 0.21], 2)
    fim = Vector(linha[-1])
    t = (fim - Vector(linha[-2])).normalized()
    pele(q, "Rabo", voltas(linha, rs, 9), GELO, pontas=(None, tuple(fim + t * 0.12)))
    gema(q, "Rabo", tuple(fim - t * 0.02), tuple(t + Vector((0, 0.1, 0))), 0.92, 0.2, VIDRO, CIANO, giro=0.4)
    for i, (x, z, comp, r) in enumerate(((0.7, 0.5, 0.62, 0.135), (-0.7, 0.5, 0.62, 0.135), (0.0, -0.85, 0.55, 0.125), (0.55, -0.45, 0.4, 0.1), (-0.55, -0.45, 0.4, 0.1))):
        gema(q, "Rabo", tuple(fim - t * 0.06 + Vector((x * 0.1, 0, z * 0.1))), tuple(t * 0.9 + Vector((x, 0.1, z))), comp, r, VIDRO, CIANO, giro=i)

    # ---- a cabeça de lobo, larga na bochecha
    m.junta("Cabeca", (0, 1.88, -1.04))
    cz = -1.26
    cranio = [(1.72, 0.58, 0.45, 0.44), (1.88, 0.88, 0.6, 0.6), (2.12, 0.99, 0.68, 0.67), (2.38, 0.94, 0.68, 0.65), (2.63, 0.76, 0.6, 0.55), (2.81, 0.46, 0.4, 0.35)]
    pele(q, "Cabeca", [deitada(y, a, f, b, z=cz) for y, a, f, b in cranio], lambda i, k: NEVE if i < 1 or (i == 1 and k not in (7, 8)) or (i == 2 and k in (1, 2, 3, 12,
        13, 14)) else GELO, pontas=((0, 1.62, cz), (0, 2.89, cz)))
    cara = casco(m, "Cabeca")
    # o topete de cristal
    for i, (x, z, comp, r, abre) in enumerate(((0.0, -1.34, 0.86, 0.165, 0.0), (-0.24, -1.26, 0.6, 0.125, -0.5), (0.24, -1.26, 0.6, 0.125, 0.5))):
        gema(q, "Cabeca", em_cima(cara, x, z), (abre, 1, 0.3), comp, r, ANIL, CIANO, giro=0.5 + i, material="")
    # os tufos de gelo na bochecha
    for s in (-1, 1):
        for y, z, comp, cai, g in ((2.35, -1.2, 0.46, 0.14, 0.2), (2.11, -1.26, 0.58, -0.08, 0.22), (1.88, -1.34, 0.46, -0.26, 0.19)):
            b = Vector((s * 0.76, y, z))
            mecha(q, "Cabeca", NEVE, [tuple(b), tuple(b + Vector((s * comp * 0.55, cai * 0.3, 0.1))), tuple(b + Vector((s * comp * 0.9, cai * 0.8, 0.3)))],
                [g, g * 0.92, g * 0.5], [g * 0.8, g * 0.7, g * 0.34], (0, 1, 0), ponta=0.75)
    fy = 1.87
    focinho = [em_pe(fy, z, a, cima, 0.105, n=14, eb=4.5) for z, a, cima in ((-1.62, 0.54, 0.33), (-1.87, 0.54, 0.32), (-2.08, 0.485, 0.28), (-2.24, 0.375, 0.22), (-2.33, 0.225, 0.14))]
    pele(q, "Cabeca", focinho, lambda i, k: TINTA if k in (0, 1, 12, 13) and i < 3 else NEVE, pontas=(None, (0, fy + 0.01, -2.38)))
    nariz(q, 2.09, -2.29, 0.21, luz=NEVE)
    q.sphere("Cabeca", TINTA, 1.0, pos=(0, 1.77, -1.8), scale=(0.35, 0.1, 0.14), segments=5, rings=3)
    boca_fechada(q, m, "Boca", "Cabeca", (0, 1.77, -1.72), 1.745, (-1.62, -1.83, -2.04, -2.19, -2.28), (0.45, 0.485, 0.45, 0.355, 0.205), (0.17, 0.19, 0.18, 0.15, 0.095), NEVE)
    # o sorriso de lado, e a presa que ele não esconde
    for s, sobe in ((-1, 0.1), (1, 0.0)):
        q.tube("Cabeca", TINTA, [(s * 0.505, 1.775, -1.86), (s * 0.565, 1.79 + sobe * 0.3, -1.8), (s * 0.62, 1.84 + sobe, -1.75)], [0.015, 0.03, 0.014], segments=4, cap_rings=1)
    q.lathe("Boca", NEVE, [(0.058, -0.04), (0.054, 0.06), (0.0, 0.17)], segments=6, pos=(-0.29, 1.77, -2.14), rot=(-8, 0, 8))
    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        bola = olho(q, m, label, "Cabeca", cara, s * 0.41, 2.32, 0.24, 0.25, GELO, CIANO, olhar=(-s * 4, 0), leve=True, seg=18, fino=18, branco=TINTA, menina=0.86,
            pupila=0.5, aceso="Neon", luz=NEVE, abre=(66, 16))
        capuz(q, "Cabeca", GELO, bola)
        sobrancelha(q, cara, ANIL, [(s * 0.13, 2.42), (s * 0.41, 2.6), (s * 0.73, 2.65)], 0.105, fora=0.06, lisa=1)
        orelha = "OrelhaE" if s < 0 else "OrelhaD"
        m.orelha(orelha, (s * 0.56, 2.6, cz + 0.05), (0, 0, 1), s * 12)
        folha(q, orelha, [(s * 0.54, 2.5, cz + 0.05), (s * 0.65, 2.8, cz + 0.05), (s * 0.74, 3.1, cz + 0.02), (s * 0.77, 3.3, cz - 0.01), (s * 0.775, 3.36, cz - 0.02)],
            [0.29, 0.29, 0.18, 0.07, 0.03], [0.12, 0.11, 0.085, 0.05, 0.025],
              (1, 0.1 * s, 0.15 * s), GELO, dentro=ANIL, n=8, faixa=(0, 3))
    PONTOS[nome] = {"boca": (0, 1.78, -2.26), "ombro": 1.75, "solto": ("Corpo", "X", 25), "palpebra": (66, 16)}
    gema(q, "Solto", (0, 1.52, -1.36), (0, -1, -0.42), 0.52, 0.15, CIANO, CIANO, material="Neon")
    return m


# ---------------------------------------------------------------------------------------------------------------------------- 2. o Anjo

CREME, NUVEM, MEL, LUZ, AMBAR, ROSA, SOL = C("FFEED4"), C("FFFBF2"), C("F4B044"), C("FFDC7E"), C("F59A22"), C("FF9C98"), C("FFC326")


def asa_de_pena(q, label, s, ombro, dobra):
    """Uma asa de três camadas, pensada aberta (u para fora, v para cima, a face bonita para a frente) e desenhada dobrada."""
    o = Vector(ombro)

    def lugar(u, v, w=0.0):
        p = dobra @ Vector((u, v, -w))
        return (s * (o.x + p.x), o.y + p.y, o.z + p.z)
    frente_ = dobra @ Vector((0, 0, -1))
    n = (s * frente_.x, frente_.y, frente_.z)
    osso, rs = curve([(0.0, 0.0, 0.0), (0.4, 0.46, 0.02), (0.86, 0.74, 0.03), (1.28, 0.76, 0.02)], [0.15, 0.17, 0.15, 0.09], 2)
    ps = [Vector(p) for p in osso]

    def em(t):
        x = t * (len(ps) - 1)
        i = min(int(x), len(ps) - 2)
        return ps[i].lerp(ps[i + 1], x - i)
    aneis = voltas([lugar(p.x, p.y, 0.04) for p in ps], rs, 5)
    fim = lugar(ps[-1].x + 0.1, ps[-1].y - 0.01, 0.04)
    pele(q, label, aneis, NUVEM, pontas=(None, fim))
    macio(q, [p for a in aneis for p in a] + [fim])

    def pluma(t, ang, comp, larg, gross, w, ponta, corte, **k):
        b = em(t)
        a = math.radians(ang)
        fim_ = (b.x + math.cos(a) * comp, b.y + math.sin(a) * comp)
        pena(q, label, lugar(b.x, b.y, w), lugar(fim_[0], fim_[1], w * 0.6), larg, gross, NUVEM, ponta, n, corte=corte, **k)
    for i, comp in enumerate((1.12, 1.3, 1.34, 1.26, 1.14, 1.04)):  # as grandes, da ponta
        pluma(1.0 - 0.075 * i, 32 - 15.5 * i, comp, 0.17, 0.05, -0.01 - 0.014 * i, LUZ, 1)
    for i, comp in enumerate((0.98, 0.92, 0.84, 0.72)):  # as do braço
        pluma(0.56 - 0.13 * i, -58 - 8 * i, comp, 0.175, 0.05, -0.1, LUZ, 1)
    for i in range(6):  # as curtinhas, por cima
        pluma(0.95 - 0.16 * i, 14 - 18 * i, 0.6 - 0.02 * i, 0.165, 0.07, 0.11, NUVEM, 3, forma=((0.1, 0.8), (0.7, 1.0)))


def cao_anjo():
    """O santinho do quintal: um algodão de asa e auréola que já comeu o chinelo e jura que não foi ele."""
    nome = "CaoAnjo"
    m = Cao(nome, LIMITE, view=(-0.8, 0.3, -1.4))
    q = Q(m)
    m.junta("Corpo", (0, 0.92, 0.0))
    corpo = [em_pe(1.08, 1.02, 0.24, 0.22, 0.2), em_pe(1.07, 0.86, 0.54, 0.45, 0.45), em_pe(1.04, 0.48, 0.7, 0.55, 0.57), em_pe(1.02, 0.0, 0.73, 0.55, 0.6), em_pe(1.07, -0.42, 0.72, 0.58, 0.62, 10),
             em_pe(1.22, -0.7, 0.62, 0.51, 0.55, 34), em_pe(1.45, -0.82, 0.5, 0.43, 0.45, 62)]
    pele(q, "Corpo", corpo, CREME, pontas=((0, 1.09, 1.1), None))
    peito = casco(m, "Corpo")
    # o babador de cachos
    for y, xs, r in ((1.1, (-0.62, -0.32, 0.0, 0.32, 0.62), 0.21), (0.89, (-0.49, -0.17, 0.17, 0.49), 0.21), (0.69, (-0.32, 0.0, 0.32), 0.195), (0.52, (0.0, ), 0.17)):
        for x in xs:
            p = Vector(frente(peito, x, y, -0.02))
            cacho(q, "Corpo", NUVEM, tuple(p), r, (x * 1.1, 0.05, -1))
    # a coleira de ouro e a estrela
    pele(q, "Corpo", [em_pe(1.36, -0.8, 0.52, 0.44, 0.48, 52), em_pe(1.38, -0.83, 0.66, 0.56, 0.66, 52), em_pe(1.49, -0.89, 0.64, 0.53, 0.64, 56),
        em_pe(1.53, -0.88, 0.5, 0.42, 0.46, 56)], lambda i, k: OURO if k < 5 or k > 8 else None, material="Metal")
    m.junta("Solto", (0, 1.15, -1.42))
    pontas = [(math.sin(math.pi * i / 5) * (0.2 if i % 2 == 0 else 0.1), math.cos(math.pi * i / 5) * (0.2 if i % 2 == 0 else 0.1)) for i in range(10)]
    g = Q(q, (0, 0.97, -1.5), (-8, 0, 0), label="Solto")
    pele(g, "Solto", [[(x, y, 0.0) for x, y in pontas]], OURO, pontas=(None, (0, 0, -0.09)), centros=[(0, 0, 1)], material="Metal")
    pele(g, "Solto", [[(x, y, 0.0) for x, y in pontas]], OURO, pontas=(None, (0, 0, 0.05)), centros=[(0, 0, -1)], material="Metal")
    m.duro([no_mundo(g, p) for p in [(x, y, 0.0) for x, y in pontas] + [(0, 0, -0.09), (0, 0, 0.05)]])
    # as patinhas de meia cor de mel
    fp = [(0.0, 0.24, 0.33, 0.2), (0.09, 0.295, 0.39, 0.24), (0.23, 0.27, 0.32, 0.24), (0.38, 0.215, 0.215, 0.215), (0.44, 0.27, 0.27, 0.27), (0.66, 0.27, 0.27, 0.28), (0.98, 0.22, 0.22, 0.24)]
    tp = [(0.0, 0.24, 0.33, 0.2), (0.09, 0.295, 0.39, 0.24), (0.23, 0.27, 0.31, 0.24), (0.38, 0.22, 0.22, 0.22), (0.44, 0.28, 0.28, 0.28), (0.66, 0.33, 0.33, 0.36), (0.98, 0.26, 0.26, 0.28)]
    for s, lado in ((-1, "E"), (1, "D")):
        for parte, x, z, perfil, dz in (("PataF", 0.42, -0.58, fp, 0.1), ("PataT", 0.44, 0.6, tp, -0.05)):
            r = parte + lado
            m.junta(r, (s * x, 0.9, z))
            pata(q, m, r, s * x, z, perfil, CREME, meia=3, meia_cor=MEL, dx=-s * 0.03, dz=dz, n=9, tampa=False)
    # o rabo: uma pluma que se enrola, de ponta solta
    m.junta("Rabo", (0, 1.26, 0.92), (0, 1, 0))
    linha, rs = curve([(0, 1.18, 0.84), (0, 1.36, 1.2), (0, 1.8, 1.4), (0, 2.22, 1.2), (0, 2.24, 0.84), (0, 1.94, 0.76), (0, 1.86, 0.98)], [0.17, 0.27, 0.32, 0.29, 0.23, 0.17, 0.08], 2)
    aneis = voltas(linha, rs, 7)
    fim = Vector(linha[-1]) + (Vector(linha[-1]) - Vector(linha[-2])).normalized() * 0.12
    pele(q, "Rabo", aneis, lambda i, k: NUVEM if i >= 2 else CREME, pontas=(None, tuple(fim)))
    macio(q, [p for v in aneis for p in v])
    # as asas
    dobra = giro(y=-78, x=0, z=0) @ giro(z=-32)
    dobra = Matrix.Rotation(math.radians(20), 3, "Z") @ dobra
    PONTOS[nome] = {}
    asa_abre(nome, dobra, giro(y=-14, z=16), giro(x=84, y=0, z=-20))
    for s, label in ((-1, "AsaE"), (1, "AsaD")):
        m.junta(label, (s * 0.4, 1.42, -0.22), (0, 1, 0))
        asa_de_pena(q, label, s, (0.4, 1.42, -0.22), dobra)

    # ---- a cabeça: uma bola de algodão
    m.junta("Cabeca", (0, 1.52, -0.76))
    cz = -0.92
    cranio = [(1.4, 0.55, 0.44, 0.42), (1.57, 0.84, 0.62, 0.6), (1.81, 0.95, 0.69, 0.67), (2.08, 0.93, 0.69, 0.67), (2.32, 0.79, 0.64, 0.59), (2.51, 0.55, 0.5, 0.44)]
    pele(q, "Cabeca", [deitada(y, a, f, b, z=cz, e=2.5) for y, a, f, b in cranio], CREME, pontas=(None, (0, 2.62, cz)))
    cara = casco(m, "Cabeca")
    for s in (-1, 1):  # as bochechas de algodão
        for x, y, z, r in ((0.86, 1.86, -1.0, 0.27), (0.72, 1.53, -1.1, 0.26)):
            cacho(q, "Cabeca", NUVEM, (s * x, y, z), r, (s * 1.0, -0.15, -0.3), seg=8, rings=3)
    fy = 1.6
    focinho = [em_pe(fy, z, a, cima, 0.105, n=14, eb=4.5) for z, a, cima in ((-1.28, 0.45, 0.25), (-1.48, 0.455, 0.255), (-1.66, 0.42, 0.23), (-1.79, 0.34, 0.19), (-1.87, 0.205, 0.125))]
    pele(q, "Cabeca", focinho, lambda i, k: TINTA if k in (0, 1, 12, 13) and i < 3 else NUVEM, pontas=(None, (0, fy, -1.92)))
    nariz(q, 1.765, -1.84, 0.165, luz=NUVEM, seg=10)
    q.sphere("Cabeca", TINTA, 1.0, pos=(0, 1.5, -1.42), scale=(0.31, 0.1, 0.14), segments=5, rings=3)
    boca_fechada(q, m, "Boca", "Cabeca", (0, 1.5, -1.36), 1.477, (-1.26, -1.44, -1.61, -1.73, -1.8), (0.36, 0.375, 0.345, 0.26, 0.15), (0.13, 0.145, 0.135, 0.11, 0.07), NUVEM, lingua=False)
    # a língua, com a pontinha para fora e para o lado
    folha(q, "Boca", [(0.0, 1.48, -1.42), (0.08, 1.495, -1.64), (0.15, 1.495, -1.86), (0.165, 1.41, -1.94), (0.17, 1.32, -1.94)], [0.2, 0.16, 0.1, 0.095, 0.05],
        [0.045, 0.045, 0.032, 0.032, 0.02], (1, 0, 0), LINGUA, n=6)
    for s, sobe in ((-1, 0.0), (1, 0.05)):  # o sorriso de quem aprontou, mais de um lado, e a bochecha lá em cima
        q.tube("Cabeca", TINTA, [(s * 0.42, 1.52, -1.52), (s * 0.53, 1.56 + sobe * 0.5, -1.47), (s * 0.63, 1.7 + sobe, -1.44)], [0.014, 0.029, 0.013], segments=4, cap_rings=1)
        p, nn, _, _ = cara.ray_cast(Vector((s * 0.76, 1.82, -9)), Vector((0, 0, 1)))
        q.dome("Cabeca", ROSA, 0.135, 0.04, pos=tuple(p), rot=aim(tuple(nn if nn.z < 0 else -nn)), scale=(1.15, 1, 0.8), segments=12, rings=2)
    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        olho(q, m, label, "Cabeca", cara, s * 0.36, 2.09, 0.275, 0.32, CREME, AMBAR, ang=36, olhar=(4, 5), leve=True, seg=18, fino=18, menina=0.82, pupila=0.72, luz=NUVEM, branco=NUVEM,
             brilho=((-0.3, 0.38, 0.42), (0.3, -0.34, 0.19)))
        orelha = "OrelhaE" if s < 0 else "OrelhaD"
        m.orelha(orelha, (s * 0.62, 2.38, cz + 0.05), (0, 0, 1), s * 30)
        folha(q, orelha, [(s * 0.54, 2.36, cz + 0.05), (s * 0.78, 2.53, cz + 0.05), (s * 1.02, 2.53, cz + 0.03), (s * 1.2, 2.38, cz + 0.0), (s * 1.29, 2.18, cz - 0.03),
            (s * 1.31, 2.04, cz - 0.05)], [0.17, 0.25, 0.3, 0.29, 0.21, 0.09], [0.1, 0.1, 0.095, 0.085, 0.065, 0.04],
              (0.1 * s, 0.6, -0.8), CREME, dentro=MEL, n=6, faixa=(1, 5))
    # o topete de cachos, caindo na testa por cima dos olhos
    for x, y, z, r in ((0.0, 2.5, cz - 0.56, 0.23), (-0.34, 2.52, cz - 0.52, 0.225), (0.34, 2.52, cz - 0.52, 0.225), (-0.62, 2.42, cz - 0.38, 0.2),
        (0.62, 2.42, cz - 0.38, 0.2), (-0.2, 2.66, cz - 0.28, 0.26), (0.22, 2.66, cz - 0.26, 0.26), (0.0, 2.68, cz + 0.12, 0.34)):
        cacho(q, "Cabeca", NUVEM, (x, y, z), r, (x * 1.2, 1, -0.9 if z < cz - 0.3 else 0.0 if z < cz else 0.35), seg=7, rings=3)
    # uma sobrancelha de anjo e a outra de quem aprontou
    franja = casco(m, "Cabeca", cores=[NUVEM])
    sobrancelha(q, franja, MEL, [(-0.22, 2.5), (-0.36, 2.56), (-0.5, 2.51)], 0.065, seg=5, fora=0.05, lisa=1)
    sobrancelha(q, franja, MEL, [(0.22, 2.61), (0.38, 2.7), (0.54, 2.64)], 0.065, seg=5, fora=0.045, lisa=1)
    # a auréola
    m.junta("Aro", (0, 3.4, cz + 0.1), (1, 0, 0))
    q.torus("Aro", SOL, 0.52, 0.08, pos=(0, 3.4, cz + 0.1), rot=(-18, 0, 0), segments=22, tube_segments=4, material="Neon")
    PONTOS[nome] |= {"boca": (0, 1.53, -1.82), "ombro": 1.55, "solto": ("Corpo", "X", 28), "aro": ("Cabeca", (1, 0, 0)),
                     "bolas": {("Aro", "FFC326"): [((0.52 * math.cos(a), 3.4 + 0.16 * math.sin(a), cz + 0.1 + 0.49 * math.sin(a)), 0.085) for a in (math.pi * i / 7 for i in range(14))]}}
    return m


# -------------------------------------------------------------------------------------------------------------------- 3. o Bafo de Fogo

CARVAO, VINHO, COURO, FOGO, LARANJA, CHAMA, FUMACA = C("43313C"), C("7A2233"), C("C0551F"), C("FF3B1C"), C("FF7A14"), C("FFBC28"), C("BFB2B8")


def labareda(q, label, cor, base, para, comp, r, vira=(0, 1, 0), curva=0.35, n=6, forma=((-0.06, 0.66), (0.28, 1.0), (0.64, 0.66)), material="Neon"):
    """Uma língua de fogo gorda: sai para `para`, engorda e entorta para `vira` até a ponta. Sombra lisa, enterrada pela base."""
    b, d, v = Vector(base), Vector(para).normalized(), Vector(vira)

    def meio(t):
        return b + d * comp * t + v * comp * curva * t * abs(t)
    aneis = []
    for t, k in forma:
        ax, _, dn = axes(tuple((meio(t + 0.05) - meio(t - 0.05)).normalized()))
        c = meio(t)
        aneis.append([tuple(c + (ax * math.cos(a) + dn * math.sin(a)) * r * k) for a in (2 * math.pi * i / n for i in range(n))])
    pele(q, label, aneis, cor, pontas=(None, tuple(meio(1.0))), material=material)
    macio(q, [p for a in aneis for p in a] + [tuple(meio(1.0))])


def rachadura(q, label, cor, tree, pts, larg, fora=0.012, material="Neon"):
    """Uma rachadura acesa: a fita em zigue-zague que assenta na pele do `tree`, fina nas duas pontas. pts: pontos por perto da pele."""
    linha = []
    for i, p in enumerate(pts):
        if i:
            linha.append((Vector(pts[i - 1]) + Vector(p)) / 2)
        linha.append(Vector(p))
    pele_ = [tree.find_nearest(p)[:2] for p in linha]
    n = len(pele_)
    fita, dentro = [], []
    for i, (p, nn) in enumerate(pele_):
        t = (pele_[min(i + 1, n - 1)][0] - pele_[max(i - 1, 0)][0]).normalized()
        lado = nn.cross(t).normalized()
        k = larg * (0.0 if i in (0, n - 1) else 0.55 + 0.45 * math.sin(math.pi * i / (n - 1)))
        fita.append([tuple(p + nn * fora - lado * k), tuple(p + nn * fora + lado * k)])
        dentro.append(tuple(p - nn * 0.3))
    pele(q, label, fita, cor, fecha=False, centros=dentro, material=material)


def chifre(q, label, cor, pts, raios, lados=7, liso=2, material=""):
    """Um chifre que segue a linha, com a ponta fina. cor: uma só ou cor(i, k), como na pele()."""
    linha, rs = curve(pts, raios, liso) if liso > 1 else (pts, raios)
    fim = Vector(linha[-1]) + (Vector(linha[-1]) - Vector(linha[-2])).normalized() * rs[-1] * 1.8
    aneis = voltas(linha, rs, lados)
    pele(q, label, aneis, cor, pontas=(None, tuple(fim)), material=material)
    macio(q, [p for v in aneis for p in v])


def asa_de_morcego(q, label, s, ombro, dobra, pano, osso_, tam=1.0):
    """O braço, os três dedos e o pano de beirada em concha, com a barriga para trás; pensada aberta como a de pena e desenhada dobrada."""
    o = Vector(ombro)

    def lugar(p, w=0.0):
        v = dobra @ Vector((p[0] * tam, p[1] * tam, -w * tam))
        return Vector((s * (o.x + v.x), o.y + v.y, o.z + v.z))
    f = dobra @ Vector((0, 0, -1))
    n = Vector((s * f.x, f.y, f.z))
    cotovelo, pulso = (0.42, 0.68), (1.02, 0.98)
    dedos = [[pulso, (1.5, 1.42), (2.16, 1.44)], [pulso, (1.62, 0.78), (2.12, 0.28)], [pulso, (1.24, 0.34), (1.34, -0.46)]]
    corpo = [cotovelo, (0.2, 0.05), (0.28, -0.6)]

    def em(l, t):
        ps, _ = curve([(a, b, 0.0) for a, b in l], [1] * len(l), 4)
        x = t * (len(ps) - 1)
        i = min(int(x), len(ps) - 2)
        return Vector(ps[i]).lerp(Vector(ps[i + 1]), x - i)
    for a, b in ((dedos[0], dedos[1]), (dedos[1], dedos[2]), (dedos[2], corpo)):
        linhas = []
        for j, t in enumerate((0.0, 0.55, 1.0)):
            linha = []
            for k in range(5):
                u = k / 4
                tt = t * (1 - 0.2 * math.sin(math.pi * u))
                p = em(a, tt).lerp(em(b, tt), u)
                linha.append(lugar(p, -0.16 * math.sin(math.pi * u) * math.sin(math.pi * min(t, 0.8) * 0.7)))
            linhas.append(linha)
        for lado in (1, -1):
            face = [[tuple(p + n * lado * (0.012 if j < 2 else 0.0)) for p in l] for j, l in enumerate(linhas)]
            dentro = [[tuple(p - n * lado * 0.1) for p in l] for l in linhas]
            pele(q, label, face, pano, fecha=False, centros=dentro)
    braco, rs = curve([(0.0, 0.0, 0.0), (*cotovelo, 0.0), (*pulso, 0.0)], [0.13 * tam, 0.115 * tam, 0.09 * tam], 2)
    aneis = voltas([tuple(lugar(p)) for p in braco], rs, 5)
    pele(q, label, aneis, osso_)
    macio(q, [p for v in aneis for p in v])
    for l in dedos:
        chifre(q, label, osso_, [tuple(lugar(p)) for p in l], [0.09 * tam, 0.066 * tam, 0.028 * tam], lados=4, liso=1)
    labareda(q, label, osso_, tuple(lugar(pulso)), tuple(lugar((pulso[0] - 0.1, pulso[1] + 1.0)) - lugar(pulso)), 0.36 * tam, 0.095 * tam, curva=0, n=4, forma=((-0.1, 1.0), (0.5, 0.7)), material="")


def cao_dragao():
    """O Bafo de Fogo: um cachorrão de carvão que virou brasa por dentro. Racha aceso, bufa fumaça, tem fogo no lugar da crina e a língua para fora, porque
    está com calor. (O nome do modelo é CaoDragao; o do jogo é outro.)"""
    nome = "CaoDragao"
    m = Cao(nome, LIMITE, view=(-1.0, 0.3, -1.3))
    q = Q(m)
    m.junta("Corpo", (0, 1.04, 0.0))
    corpo = [em_pe(1.24, 1.0, 0.22, 0.2, 0.18), em_pe(1.22, 0.86, 0.5, 0.42, 0.42), em_pe(1.17, 0.48, 0.63, 0.5, 0.52), em_pe(1.18, 0.04, 0.64, 0.5, 0.5), em_pe(1.25, -0.38, 0.79, 0.6, 0.64, 6),
             em_pe(1.37, -0.72, 0.81, 0.6, 0.7, 18), em_pe(1.56, -0.94, 0.68, 0.52, 0.62, 42), em_pe(1.8, -1.05, 0.54, 0.45, 0.5, 64), em_pe(1.98, -1.08, 0.44, 0.4, 0.42, 78)]
    pele(q, "Corpo", corpo, lambda i, k: VINHO if k in (0, 13) or (k in (1, 12) and i >= 4) else CARVAO, pontas=((0, 1.25, 1.08), None))
    costas = casco(m, "Corpo")
    # as rachaduras: a da espinha, com os galhos, e as dos lados
    rachadura(q, "Corpo", LARANJA, costas, [(0.03, 2.0, -0.3), (0.13, 1.9, -0.04), (-0.09, 1.9, 0.18), (0.1, 1.9, 0.46), (-0.05, 1.9, 0.68), (0.03, 1.8, 0.92)], 0.052)
    for s in (-1, 1):
        rachadura(q, "Corpo", LARANJA, costas, [(s * 0.09 + 0.02, 1.9, 0.02), (s * 0.34, 1.72, 0.12), (s * 0.5, 1.56, -0.02), (s * 0.66, 1.34, 0.08), (s * 0.68, 1.12, -0.02)], 0.042)
        rachadura(q, "Corpo", LARANJA, costas, [(s * 0.5, 1.72, -0.42), (s * 0.7, 1.5, -0.3), (s * 0.78, 1.3, -0.42), (s * 0.8, 1.1, -0.32)], 0.036)
    rachadura(q, "Corpo", LARANJA, costas, [(0.3, 1.5, -1.5), (0.12, 1.32, -1.5), (0.22, 1.16, -1.45), (0.04, 0.98, -1.4), (0.1, 0.84, -1.2)], 0.04)  # a do peito
    # a crina de fogo: vermelha atrás, laranja no meio e amarela rente à cabeça; sempre lambendo para cima
    for cor, passo, meia, raio, y, z, comp, alto, r, deita, onda in ((FOGO, 38, 3, 0.5, 2.06, -0.74, 0.86, 0.26, 0.29, 0.5, 0.16),
        (LARANJA, 38, 2.5, 0.52, 2.1, -0.9, 0.74, 0.18, 0.25, 0.2, -0.14), (CHAMA, 46, 1.5, 0.54, 2.12, -1.02, 0.56, 0.12, 0.2, 0.0, 0.12)):
        for i in range(int(meia * 2) + 1):
            g = math.radians((i - meia) * passo)
            se, co = math.sin(g), math.cos(g)
            labareda(q, "Corpo", cor, (se * raio, y + co * raio, z), (se, co + 0.05, deita), comp + alto * co, r, vira=(onda * (1 if i % 2 else -1), 1, 0))
    for y, z, comp, r, sobe in ((2.3, -0.72, 0.85, 0.27, 0.62), (1.95, -0.6, 0.74, 0.25, 0.4)):  # e desce pela nuca
        labareda(q, "Corpo", FOGO, (0, y, z), (0, sobe, 1), comp, r)
    # as patas de brasa: a unha acesa e a rachadura subindo
    fp = [(0.0, 0.27, 0.37, 0.23), (0.1, 0.33, 0.45, 0.28), (0.26, 0.3, 0.36, 0.27), (0.46, 0.25, 0.26, 0.26), (0.84, 0.31, 0.32, 0.34), (1.24, 0.16, 0.17, 0.18)]
    tp = [(0.0, 0.27, 0.36, 0.23), (0.1, 0.32, 0.43, 0.27), (0.26, 0.29, 0.34, 0.26), (0.46, 0.24, 0.25, 0.25), (0.84, 0.33, 0.36, 0.38), (1.24, 0.17, 0.19, 0.19)]
    for s, lado in ((-1, "E"), (1, "D")):
        for parte, x, z, perfil, dx, dz in (("PataF", 0.55, -0.62, fp, -0.04, 0.08), ("PataT", 0.5, 0.62, tp, -0.05, -0.04)):
            r = parte + lado
            m.junta(r, (s * x, 0.98, z + dz))
            pata(q, m, r, s * x, z, perfil, CARVAO, dx=s * dx, dz=dz, n=8, tampa=False)
            garras(q, r, (r, LARANJA, "Neon"), s * x, z, 0.38, 0.2, comp=0.2, r=0.072, n=4)
            perna = casco(m, r)
            rachadura(q, r, LARANJA, perna, [(s * x + s * 0.2, 0.2, z - 0.36), (s * x + s * 0.07, 0.36, z - 0.34), (s * x + s * 0.2, 0.5, z - 0.24),
                (s * x + s * 0.1, 0.66, z - 0.3), (s * x + s * 0.24, 0.84, z - 0.18)], 0.036)
    # o rabo, que é um pavio
    m.junta("Rabo", (0, 1.36, 0.88), (0, 1, 0))
    linha, rs = curve([(0, 1.3, 0.82), (0, 1.38, 1.2), (0, 1.68, 1.44), (0, 2.02, 1.44)], [0.23, 0.2, 0.165, 0.13], 2)
    aneis = voltas(linha, rs, 6)
    pele(q, "Rabo", aneis, CARVAO, pontas=(None, (0, 2.1, 1.43)))
    macio(q, [p for v in aneis for p in v])
    m.junta("Solto", (0, 2.02, 1.44), (1, 0, 0))
    labareda(q, "Solto", LARANJA, (0, 2.02, 1.46), (0, 1, 0.1), 0.86, 0.27, vira=(0, 0.2, -1), curva=0.2, n=7, forma=((-0.06, 0.55), (0.18, 0.95), (0.42, 0.92), (0.7, 0.5)))
    for a in (90, 210, 330):
        x, z = math.sin(math.radians(a)), math.cos(math.radians(a))
        labareda(q, "Solto", CHAMA, (x * 0.1, 2.0, 1.44 + z * 0.1), (x, 0.55, z), 0.46, 0.13, curva=0.7)
    # as asinhas
    dobra = Matrix.Rotation(math.radians(14), 3, "Z") @ giro(y=-76) @ giro(z=-22)
    PONTOS[nome] = {}
    asa_abre(nome, dobra, giro(y=-14, z=12), giro(x=84, y=0, z=-20))
    for s, label in ((-1, "AsaE"), (1, "AsaD")):
        m.junta(label, (s * 0.36, 1.62, -0.16), (0, 1, 0))
        asa_de_morcego(q, label, s, (0.36, 1.62, -0.16), dobra, COURO, VINHO, tam=0.78)

    # ---- a cabeça de cachorrão
    m.junta("Cabeca", (0, 1.88, -1.0))
    cz = -1.24
    cranio = [(1.7, 0.55, 0.43, 0.42), (1.88, 0.83, 0.58, 0.57), (2.12, 0.92, 0.65, 0.63), (2.38, 0.88, 0.65, 0.61), (2.62, 0.7, 0.57, 0.51), (2.79, 0.42, 0.38, 0.33)]
    pele(q, "Cabeca", [deitada(y, a, f, b, z=cz, n=14) for y, a, f, b in cranio], lambda i, k: None if i < 1 and 5 <= k <= 8 else CARVAO, pontas=(None, (0, 2.86, cz)))
    cara = casco(m, "Cabeca")
    fy = 1.86
    focinho = [em_pe(fy, z, a, cima, 0.105, n=14, eb=4.5) for z, a, cima in ((-1.58, 0.52, 0.34), (-1.8, 0.525, 0.335), (-2.0, 0.49, 0.305), (-2.15, 0.39, 0.25), (-2.24, 0.24, 0.16))]
    pele(q, "Cabeca", focinho, lambda i, k: TINTA if k in (0, 1, 12, 13) and i < 3 else VINHO, pontas=(None, (0, fy + 0.02, -2.3)))
    # o narigão, com fogo lá dentro e a fumacinha
    ny, nz = 2.12, -2.2
    q.sphere("Cabeca", TINTA, 1.0, pos=(0, ny, nz), rot=(-14, 0, 0), scale=(0.25, 0.17, 0.155), segments=11, rings=5)
    q.dome("Cabeca", BRANCO, 0.06, 0.03, pos=(-0.07, ny + 0.137, nz - 0.07), rot=aim((-0.22, 0.86, -0.5)), scale=(1.5, 1, 0.7), segments=8, rings=1)
    for s in (-1, 1):
        q.dome("Cabeca", LARANJA, 0.05, 0.028, pos=(s * 0.145, ny - 0.025, nz - 0.108), rot=aim((s * 0.75, -0.15, -0.8)), scale=(1.0, 1, 1.15), segments=8, rings=1, material="Neon")
    for x, y, z, r in ((0.36, 2.04, -2.36, 0.07), (0.6, 2.07, -2.4, 0.11), (0.92, 2.2, -2.34, 0.16)):
        q.sphere("Cabeca", FUMACA, r, pos=(x, y, z), segments=8 if r > 0.12 else 6, rings=4)
    q.sphere("Cabeca", LARANJA, 1.0, pos=(0, 1.76, -1.72), scale=(0.33, 0.1, 0.12), segments=6, rings=3, material="Neon")  # a garganta acesa
    boca_fechada(q, m, "Boca", "Cabeca", (0, 1.76, -1.66), 1.735, (-1.56, -1.77, -1.97, -2.1, -2.18), (0.43, 0.46, 0.42, 0.33, 0.19), (0.16, 0.18, 0.17, 0.14, 0.09), VINHO, lingua=False)
    folha(q, "Boca", [(-0.04, 1.745, -1.72), (-0.13, 1.765, -2.0), (-0.155, 1.765, -2.23), (-0.17, 1.65, -2.34), (-0.18, 1.48, -2.34), (-0.18, 1.4, -2.32)],
        [0.2, 0.18, 0.13, 0.135, 0.115, 0.06], [0.05, 0.05, 0.04, 0.04, 0.036, 0.022], (1, 0, 0), LINGUA, n=6)
    for s in (-1, 1):  # o sorriso aceso, e a pontinha da presa
        q.tube("Cabeca", LARANJA, [(s * 0.49, 1.775, -1.86), (s * 0.565, 1.82, -1.77), (s * 0.635, 1.97, -1.72)], [0.012, 0.034, 0.012], segments=4, cap_rings=1, material="Neon")
    q.lathe("Cabeca", BRANCO, [(0.0, -0.12), (0.053, 0.02), (0.055, 0.08)], segments=6, pos=(0.31, 1.77, -2.08), rot=(6, 0, 6))
    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        bola = olho(q, m, label, "Cabeca", cara, s * 0.38, 2.31, 0.255, 0.28, CARVAO, CHAMA, olhar=(-s * 3, 2), leve=True, seg=18, fino=18, menina=0.8, pupila=0.66, aceso="Neon", cilio=C("FF9A3C"))
        capuz(q, "Cabeca", CARVAO, bola)
        # a sobrancelha de fogo, com a ponta para cima
        pts = [Vector(frente(cara, s * x, y, 0.07)) for x, y in ((0.13, 2.575), (0.36, 2.69), (0.57, 2.72))] + [Vector((s * 0.74, 2.92, cz - 0.45))]
        q.tube("Cabeca", LARANJA, [tuple(p) for p in pts], [0.055, 0.1, 0.085, 0.015], segments=6, cap_rings=1, material="Neon")
        orelha = "OrelhaE" if s < 0 else "OrelhaD"
        m.orelha(orelha, (s * 0.72, 2.5, cz + 0.06), (0, 0, 1), s * 26)
        folha(q, orelha, [(s * 0.66, 2.46, cz + 0.06), (s * 0.92, 2.57, cz + 0.04), (s * 1.12, 2.42, cz - 0.02), (s * 1.2, 2.2, cz - 0.08), (s * 1.2, 2.06, cz - 0.11)],
            [0.2, 0.25, 0.22, 0.13, 0.05], [0.08, 0.085, 0.075, 0.055, 0.03],
              (0.1 * s, 0.5, -0.9), VINHO, n=6)
        chifre(q, "Cabeca", lambda i, k: ("Cabeca", LARANJA, "Neon") if i >= 2 else ("Cabeca", TINTA),
            [(s * 0.42, 2.6, cz + 0.02), (s * 0.62, 2.84, cz + 0.02), (s * 0.68, 3.08, cz - 0.03), (s * 0.58, 3.26, cz - 0.1)], [0.14, 0.125, 0.095, 0.05], lados=8, liso=1)
    # o topete de fogo
    for x, z, comp, r, cor, abre in ((0.0, 0.0, 0.84, 0.25, LARANJA, 0.0), (-0.22, -0.14, 0.56, 0.18, CHAMA, -0.5), (0.22, -0.14, 0.6, 0.18, CHAMA, 0.45), (0.0, -0.3, 0.44, 0.17, CHAMA, 0.05)):
        labareda(q, "Cabeca", cor, em_cima(cara, x, cz + z), (abre, 1, -0.2 if z < 0 else 0.1), comp, r, vira=(0, 0.3, 1), curva=0.25)
    PONTOS[nome] |= {"boca": (0, 1.77, -2.17), "ombro": 1.6, "solto": ("Rabo", "X", 24), "fogo": ("FF3B1C", "FF7A14", "FFBC28")}
    return m


# ------------------------------------------------------------------------------------------------------------------------- 4. o Carneiro

MARINHO, GRAFITE, CINZA, AZUL, BRONZE = C("263A84"), C("4E566C"), C("8D96B0"), C("2FA2FF"), C("DE9A1F")


def almofada(q, label, cor, borda, tree, cima, baixo, larg_cima, larg_baixo, alto=0.1, gordo=0.12, n=16, e=3.0, grossa=0.13, material="Metal"):
    """Uma chapa de armadura estofada, assentada no peito e vista de frente: um cordão grosso em volta, o vinco, e a almofada cheia no meio. De `baixo` a
    `cima`, com meia largura larg_baixo e larg_cima; e: 2 é redonda, 4 é quase quadrada."""
    my, hy = (cima + baixo) / 2, (cima - baixo) / 2
    volta0 = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        v = pot(math.sin(a), e)
        volta0.append((pot(math.cos(a), e) * (larg_baixo + (larg_cima - larg_baixo) * (v + 1) / 2), v))

    def volta(k, fora):  # k: quanto a beirada entra, em studs
        return [frente(tree, x * (1 - k / max(larg_cima, larg_baixo)), my + v * (hy - k), fora) for x, v in volta0]
    dentro = grossa * 1.05
    aneis = [volta(0.0, -0.07), volta(-0.02, alto * 0.65), volta(grossa * 0.42, alto), volta(grossa * 0.9, alto * 0.62), volta(dentro, alto * 0.3),
        volta(dentro + (hy - dentro) * 0.45, alto * 0.3 + gordo * 0.8)]
    topo = frente(tree, 0.0, my, alto * 0.3 + gordo)
    meio = tuple(sum((Vector(p) for p in aneis[1]), Vector()) / n + Vector((0, 0, 0.1)))
    fundo = [[tuple(Vector(p) + Vector((0, 0, 0.6))) for p in v] for v in aneis]
    pele(q, label, aneis[:2], borda, centros=[meio, meio], material=material)
    pele(q, label, aneis[1:5], borda, centros=fundo[1:5], material=material)
    nucleo = tuple(sum((Vector(p) for p in aneis[4]), Vector()) / n + Vector((0, 0, 0.3)))
    pele(q, label, aneis[4:], cor, centros=[nucleo, nucleo], material=material)
    pele(q, label, aneis[5:], cor, pontas=(None, topo), centros=[tuple(Vector(topo) + Vector((0, 0, 0.8)))], material=material)
    macio(q, [p for v in aneis[1:] for p in v] + [topo])


def escudo(q, label, cor, borda, c, h, eixo, n=12, material="Metal"):
    """O escudo redondo do ombro: o cordão grosso em volta e a cúpula cheia no meio, na casca do elipsoide de centro c e meios-eixos h."""
    ax, nr, dn = axes(eixo)

    def ponto(ang, a, f):
        th = math.radians(ang)
        d = nr * math.cos(th) + (ax * math.cos(a) - dn * math.sin(a)) * math.sin(th)
        return tuple(Vector((c[0] + h[0] * d.x, c[1] + h[1] * d.y, c[2] + h[2] * d.z)) + Vector((d.x / h[0], d.y / h[1], d.z / h[2])).normalized() * f)

    def volta(ang, f):
        return [ponto(ang, 2 * math.pi * i / n, f) for i in range(n)]
    cordao = [volta(41, 0.0), volta(47, 0.1), volta(60, 0.11), volta(68, -0.12)]
    cupula = [volta(43, 0.015), volta(25, 0.09)]
    pele(q, label, cordao, borda, centros=[c] * 4, material=material)
    pele(q, label, cupula, cor, pontas=(None, ponto(0, 0, 0.11)), centros=[c] * 2, material=material)
    macio(q, [p for v in cordao[:3] + cupula for p in v] + [ponto(0, 0, 0.11)])


def cao_carneiro():
    """O chefão: uma muralha de lã com dois chifres de ouro. Não corre atrás de ninguém: anda, e a rua abre. Tem um dente de ouro e adora cafuné."""
    nome = "CaoCarneiro"
    m = Cao(nome, LIMITE, view=(-1.0, 0.25, -1.35))
    q = Q(m)
    m.junta("Corpo", (0, 1.4, 0.0))
    corpo = [em_pe(1.52, 1.3, 0.3, 0.28, 0.24), em_pe(1.52, 1.14, 0.68, 0.56, 0.54), em_pe(1.47, 0.68, 0.86, 0.66, 0.66), em_pe(1.49, 0.14, 0.86, 0.66, 0.64), em_pe(1.6, -0.36, 1.05, 0.78, 0.8, 6),
             em_pe(1.74, -0.78, 1.1, 0.78, 0.9, 16), em_pe(1.98, -1.08, 0.92, 0.66, 0.8, 38), em_pe(2.24, -1.2, 0.72, 0.56, 0.62, 58), em_pe(2.44, -1.22, 0.58, 0.5, 0.5, 76)]
    pele(q, "Corpo", corpo, MARINHO, pontas=((0, 1.53, 1.4), None))
    peito = casco(m, "Corpo")
    # a armadura: duas almofadas de ouro no peito, a de cima por cima da outra, e um escudo em cada ombro
    almofada(q, "Corpo", OURO, BRONZE, peito, 1.62, 0.95, 0.64, 0.4, alto=0.1, gordo=0.16, n=14, e=2.6, grossa=0.12)
    almofada(q, "Corpo", OURO, BRONZE, peito, 2.3, 1.4, 0.74, 0.8, alto=0.16, gordo=0.22, n=16, e=3.0, grossa=0.13)
    for s in (-1, 1):
        p, nn, _, _ = peito.ray_cast(Vector((s * 4, 1.62, -0.66)), Vector((-s, 0, 0)))
        c, eixo = tuple(p + Vector((-s * 0.3, 0, 0))), (s, 0.22, -0.12)
        escudo(q, "Corpo", OURO, BRONZE, c, (0.5, 0.62, 0.64), eixo)
    # o medalhão: a pedra azul numa moldura de ouro
    m.junta("Solto", (0, 2.05, -1.98))
    g = Q(q, (0, 1.78, -2.08), (-6, 0, 0), label="Solto")
    pele(g, "Solto", [[(math.sin(2 * math.pi * k / 8) * r, math.cos(2 * math.pi * k / 8) * r, z) for k in range(8)] for r,
        z in ((0.27, 0.12), (0.29, -0.04), (0.19, -0.1))], OURO, centros=[(0, 0, 0.1)] * 3, material="Metal")
    joia = [[(math.sin(2 * math.pi * k / 8) * r, math.cos(2 * math.pi * k / 8) * r, z) for k in range(8)] for r, z in ((0.21, -0.05), (0.13, -0.18))]
    pele(g, "Solto", joia, AZUL, pontas=(None, (0, 0, -0.19)), centros=[(0, 0, 0.1)] * 2, material="Neon")
    m.duro([no_mundo(g, p) for v in joia for p in v] + [no_mundo(g, (0, 0, -0.19))])
    # a lã: no pescoço, nas costas e na garupa
    for g, r in ((-104, 0.36), (-52, 0.38), (0, 0.38), (52, 0.38), (104, 0.36)):
        se, co = math.sin(math.radians(g)), math.cos(math.radians(g))
        cacho(q, "Corpo", GRAFITE, (se * 0.76, 2.32 + co * 0.52, -0.84), r, (se, co, 0.35), alto=1.05)
    for z, xs, r in ((-0.5, (-0.78, -0.27, 0.27, 0.78), 0.34), (-0.08, (-0.86, -0.42, 0.0, 0.42, 0.86), 0.35), (0.34, (-0.74, -0.25, 0.25, 0.74), 0.35),
        (0.76, (-0.5, 0.0, 0.5), 0.35), (1.1, (-0.24, 0.24), 0.28)):
        for x in xs:
            p = Vector(em_cima(peito, x, z, -0.06))
            cacho(q, "Corpo", GRAFITE, tuple(p), r, (x * 0.9, 1, 0.12 * z), alto=0.95)
    # as patas de coluna, de ponteira de ouro
    fp = [(0.0, 0.35, 0.46, 0.3), (0.12, 0.43, 0.56, 0.37), (0.32, 0.4, 0.46, 0.36), (0.54, 0.33, 0.34, 0.34), (0.98, 0.43, 0.45, 0.47), (1.46, 0.22, 0.24, 0.26)]
    tp = [(0.0, 0.34, 0.44, 0.29), (0.12, 0.41, 0.53, 0.35), (0.32, 0.38, 0.43, 0.34), (0.54, 0.32, 0.33, 0.33), (0.98, 0.44, 0.48, 0.5), (1.46, 0.22, 0.26, 0.26)]
    for s, lado in ((-1, "E"), (1, "D")):
        for parte, x, z, perfil, dx, dz in (("PataF", 0.7, -0.7, fp, -0.04, 0.08), ("PataT", 0.6, 0.82, tp, -0.04, -0.04)):
            r = parte + lado
            m.junta(r, (s * x, 1.24, z + dz))
            pata(q, m, r, s * x, z, perfil, MARINHO, meia=2, meia_cor=(r, OURO, "Metal"), dx=s * dx, dz=dz, n=9, tampa=False)
            garras(q, r, (r, OURO, "Metal"), s * x, z, 0.47, 0.25, comp=0.21, r=0.1, y=0.13, n=4)
    # o rabo curto, com um novelo na ponta
    m.junta("Rabo", (0, 1.74, 1.22), (0, 1, 0))
    linha, rs = curve([(0, 1.66, 1.1), (0, 1.84, 1.38), (0, 2.12, 1.48)], [0.22, 0.19, 0.15], 2)
    aneis = voltas(linha, rs, 7)
    pele(q, "Rabo", aneis, MARINHO)
    macio(q, [p for v in aneis for p in v])
    q.sphere("Rabo", GRAFITE, 0.36, pos=(0, 2.34, 1.5), segments=9, rings=4)

    # ---- a cabeça
    m.junta("Cabeca", (0, 2.4, -1.16))
    cz = -1.38
    cranio = [(2.16, 0.6, 0.45, 0.44), (2.34, 0.87, 0.6, 0.58), (2.6, 0.96, 0.67, 0.64), (2.88, 0.91, 0.66, 0.62), (3.14, 0.7, 0.57, 0.51)]
    pele(q, "Cabeca", [deitada(y, a, f, b, z=cz, n=14, e=2.2) for y, a, f, b in cranio], MARINHO, pontas=(None, (0, 3.37, cz)))
    cara = casco(m, "Cabeca")
    fy = 2.32
    focinho = [em_pe(fy, z, a, cima, 0.105, n=14, eb=4.5) for z, a, cima in ((-1.74, 0.56, 0.36), (-1.96, 0.56, 0.355), (-2.16, 0.52, 0.325), (-2.31, 0.41, 0.265), (-2.4, 0.25, 0.17))]
    pele(q, "Cabeca", focinho, lambda i, k: TINTA if k in (0, 1, 12, 13) and i < 3 else CINZA, pontas=(None, (0, fy + 0.02, -2.46)))
    nariz(q, 2.6, -2.36, 0.24, luz=BRANCO, seg=11)
    q.sphere("Cabeca", TINTA, 1.0, pos=(0, 2.22, -1.88), scale=(0.37, 0.1, 0.14), segments=5, rings=3)
    boca_fechada(q, m, "Boca", "Cabeca", (0, 2.22, -1.82), 2.195, (-1.72, -1.93, -2.13, -2.27, -2.35), (0.47, 0.5, 0.465, 0.365, 0.21), (0.17, 0.19, 0.18, 0.15, 0.095), CINZA, lingua=False)
    folha(q, "Boca", [(0.0, 2.2, -1.86), (0.0, 2.225, -2.06), (0.0, 2.2, -2.24)], [0.26, 0.29, 0.2], [0.05, 0.06, 0.04], (1, 0, 0), LINGUA, n=6)
    for s, sobe in ((-1, 0.03), (1, 0.1)):  # o meio sorriso, e o dente de ouro
        q.tube("Cabeca", TINTA, [(s * 0.525, 2.225, -2.0), (s * 0.59, 2.25 + sobe * 0.4, -1.92), (s * 0.645, 2.34 + sobe, -1.87)], [0.016, 0.033, 0.015], segments=4, cap_rings=1)
    q.lathe("Boca", OURO, [(0.06, -0.05), (0.056, 0.07), (0.0, 0.18)], segments=7, pos=(0.27, 2.19, -2.4), rot=(-4, 0, -4), material="Metal")
    # os chifres enormes: uma volta inteira ao lado da cabeça, com gomos
    bolas = []
    for s in (-1, 1):
        def linha(t):
            a = math.radians(-88 + 385 * t)
            R = 0.7 - 0.16 * t
            return Vector((s * (0.3 + 1.24 * t ** 0.8), 2.98 + R * math.cos(a), cz + 0.5 + R * 0.96 * math.sin(a)))
        aneis, ts = [], []
        for g in range(7):  # cada gomo: a barriga comprida e a dobra funda
            ts += [((g + 0.0) / 7, 1.0), ((g + 0.68) / 7, 1.03), ((g + 0.86) / 7, 0.8)]
        for t, k in ts + [(1.0, 1.0)]:
            r = (0.39 * (1 - t) ** 0.7 + 0.05) * k
            tg = (linha(min(t + 0.02, 1)) - linha(max(t - 0.02, 0.0))).normalized()
            u = Vector((s, 0, 0))
            u = (u - tg * u.dot(tg)).normalized()
            v = tg.cross(u)
            aneis.append([tuple(linha(t) + (u * math.cos(b) + v * math.sin(b)) * r) for b in (2 * math.pi * k_ / 7 for k_ in range(7))])
        fim = linha(1.0) + (linha(1.0) - linha(0.97)).normalized() * 0.16
        bolas += [(tuple(linha(k / 9)), 0.39 * (1 - k / 9) ** 0.7 + 0.06) for k in range(9)]
        pele(q, "Cabeca", aneis, OURO, pontas=(None, tuple(fim)), material="Metal")
        macio(q, [p for v in aneis for p in v] + [tuple(fim)])
    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        bola = olho(q, m, label, "Cabeca", cara, s * 0.39, 2.8, 0.245, 0.25, MARINHO, AZUL, olhar=(-s * 3, 1), leve=True, seg=18, fino=18, menina=0.84, pupila=0.6, aceso="Neon", branco=BRANCO)
        capuz(q, "Cabeca", MARINHO, bola)
        sobrancelha(q, cara, GRAFITE, [(s * 0.12, 2.93), (s * 0.4, 3.08), (s * 0.7, 3.08)], 0.12, fora=0.07, lisa=1)
        orelha = "OrelhaE" if s < 0 else "OrelhaD"
        m.orelha(orelha, (s * 0.84, 2.86, cz + 0.2), (0, 0, 1), s * 24)
        folha(q, orelha, [(s * 0.78, 2.86, cz + 0.2), (s * 1.02, 2.9, cz + 0.2), (s * 1.22, 2.84, cz + 0.16), (s * 1.34, 2.72, cz + 0.12), (s * 1.38, 2.64, cz + 0.1)],
            [0.13, 0.19, 0.18, 0.11, 0.05], [0.08, 0.08, 0.07, 0.05, 0.03],
              (0.0, 1.0, -0.35), MARINHO, dentro=GRAFITE, n=6, faixa=(1, 4))
    # o topete de lã entre os chifres
    for y, z, r in ((3.2, cz - 0.44, 0.26), (3.42, cz - 0.2, 0.27), (3.5, cz + 0.12, 0.28)):
        cacho(q, "Cabeca", GRAFITE, (0, y, z), r, (0, 1, -0.9 if z < cz - 0.3 else 0.0), alto=1.0, seg=8, rings=2)
    PONTOS[nome] = {"boca": (0, 2.23, -2.34), "ombro": 2.05, "solto": ("Corpo", "X", 14), "queixo": -4, "bolas": {("Cabeca", "FFC634"): bolas}}
    return m


# ------------------------------------------------------------------------------------------------------------------------- 5. o Galáxia

INDIGO, LILAS, PEROLA, ROSADO, VIOLETA, CIANO2, ESTRELA = C("342B86"), C("9C8BEA"), C("DDD2FF"), C("EE46B4"), C("A347FF"), C("37D3FF"), C("FFDC6B")


def estrela(q, label, cor, p, normal, r, bicos=4, fundo=0.34, giro_=0.0, fora=0.014, material="Neon"):
    """Uma estrelinha chata assentada na pele: um leque de `bicos` pontas."""
    d = Vector(normal).normalized()
    ax, _, dn = axes(tuple(d))
    c = Vector(p) + d * fora
    volta = [tuple(c + (ax * math.sin(a) - dn * math.cos(a)) * r * (1.0 if i % 2 == 0 else fundo)) for i, a in enumerate(giro_ + math.pi * i / bicos for i in range(bicos * 2))]
    pele(q, label, [volta], cor, pontas=(None, tuple(c + d * r * 0.08)), centros=[tuple(c - d)], material=material)


def cao_galaxia():
    """O viajante: uma raposa que cruzou a Via Láctea atrás de um graveto. Tem um anel de planeta na barriga, um cometa no lugar do rabo e a cabeça na lua."""
    nome = "CaoGalaxia"
    m = Cao(nome, LIMITE, view=(-1.1, 0.25, -1.2))
    q = Q(m)
    m.junta("Corpo", (0, 1.34, 0.0))
    corpo = [em_pe(1.46, 0.92, 0.2, 0.18, 0.17), em_pe(1.44, 0.78, 0.43, 0.36, 0.36), em_pe(1.4, 0.42, 0.5, 0.42, 0.44), em_pe(1.4, 0.0, 0.47, 0.41, 0.42), em_pe(1.46, -0.4, 0.56, 0.47, 0.52, 8),
             em_pe(1.6, -0.7, 0.57, 0.47, 0.54, 26), em_pe(1.82, -0.92, 0.47, 0.4, 0.45, 52), em_pe(2.02, -1.0, 0.38, 0.34, 0.36, 72)]
    pele(q, "Corpo", corpo, lambda i, k: LILAS if k in (0, 13) or (k in (1, 12) and i >= 4) else INDIGO, pontas=((0, 1.47, 1.0), None))
    peito = casco(m, "Corpo")
    # o peito fofo, só na frente: três mechas gordas e claras, e a do pescoço caindo por cima delas
    for x, y, comp, gordo, abre, fora, cor, vira in ((-0.24, 1.72, 0.6, 0.25, -0.05, 0.0, PEROLA, 0.55), (0.24, 1.72, 0.6, 0.25, 0.05, 0.0, PEROLA, 0.55),
        (0.0, 1.66, 0.66, 0.25, 0.0, 0.07, PEROLA, 0.0), (0.0, 1.98, 0.5, 0.33, 0.0, 0.1, LILAS, 0.0)):
        linha = [Vector(frente(peito, x + abre * u, y - comp * u, fora + f)) for u, f in ((-0.04, -0.12), (0.26, 0.06), (0.62, 0.12), (0.92, 0.17))]
        mecha(q, "Corpo", cor, [tuple(v) for v in linha], [gordo * 0.75, gordo, gordo * 0.94, gordo * 0.58], [0.08, 0.14, 0.14, 0.09], (1, 0, vira if x > 0 else -vira), n=8, ponta=0.4)
    # as estrelinhas, e a constelação que ele jura que é um osso
    for s in (-1, 1):
        cons = []
        for y, z in ((1.62, 0.66), (1.42, 0.5), (1.6, 0.3), (1.52, 0.06), (1.68, -0.16), (1.46, -0.3)):
            p, nn, _, _ = peito.ray_cast(Vector((s * 4, y, z)), Vector((-s, 0, 0)))
            cons.append((p, nn))
        for i, (p, nn) in enumerate(cons):
            estrela(q, "Corpo", ESTRELA, tuple(p), tuple(nn), (0.1, 0.075, 0.085, 0.07, 0.115, 0.08)[i], giro_=0.3 * i)
        for (a, na), (b, nb) in zip(cons, cons[1:]):
            lado = na.cross(b - a).normalized() * 0.009
            pele(q, "Corpo", [[tuple(a + na * 0.012 - lado), tuple(a + na * 0.012 + lado)], [tuple(b + nb * 0.012 - lado), tuple(b + nb * 0.012 + lado)]], ESTRELA,
                fecha=False, centros=[tuple(a - na), tuple(b - nb)], material="Neon")
    for x, z, r in ((0.06, 0.62, 0.085), (-0.2, 0.3, 0.07), (0.16, 0.02, 0.1), (-0.12, -0.34, 0.08)):
        p = Vector(em_cima(peito, x, z, 0.0))
        estrela(q, "Corpo", ESTRELA, tuple(p), (x * 0.6, 1, 0), r, giro_=x * 5)
    # as patas finas de raposa, de meia clara
    fp = [(0.0, 0.17, 0.27, 0.15), (0.08, 0.215, 0.33, 0.185), (0.2, 0.185, 0.24, 0.175), (0.44, 0.14, 0.145, 0.15), (0.78, 0.155, 0.16, 0.175), (1.12, 0.215, 0.23, 0.26), (1.46, 0.1, 0.11, 0.13)]
    tp = [(0.0, 0.17, 0.27, 0.15), (0.08, 0.215, 0.33, 0.185), (0.2, 0.18, 0.23, 0.17), (0.46, 0.135, 0.15, 0.15, 0.12), (0.74, 0.17, 0.2, 0.2, 0.09),
        (1.08, 0.24, 0.31, 0.3), (1.46, 0.11, 0.15, 0.14)]
    for s, lado in ((-1, "E"), (1, "D")):
        for parte, x, z, perfil, dz in (("PataF", 0.37, -0.6, fp, 0.1), ("PataT", 0.37, 0.56, tp, 0.02)):
            r = parte + lado
            m.junta(r, (s * x, 1.22, z + dz))
            pata(q, m, r, s * x, z, perfil, INDIGO, meia=3, meia_cor=LILAS, dx=-s * 0.03, dz=dz, n=8, tampa=False)
    # o rabo de cometa: magenta na raiz, violeta no meio, ciano na ponta, com as mechas do rastro
    m.junta("Rabo", (0, 1.5, 0.84), (0, 1, 0))
    linha, rs = curve([(0, 1.44, 0.76), (0, 1.46, 1.1), (0, 1.8, 1.46), (0, 2.4, 1.62), (0, 3.02, 1.5), (0, 3.52, 1.14), (0, 3.86, 0.66)], [0.14, 0.3, 0.46, 0.49, 0.38, 0.21, 0.06], 2)
    aneis = voltas(linha, rs, 8)
    fim = Vector(linha[-1]) + (Vector(linha[-1]) - Vector(linha[-2])).normalized() * 0.2
    pele(q, "Rabo", aneis, lambda i, k: ROSADO if i < 4 else VIOLETA if i < 7 else CIANO2, pontas=(None, tuple(fim)))
    macio(q, [p for v in aneis for p in v] + [tuple(fim)])
    for cor, i0, comp, g, lados in ((ROSADO, 3, 1.0, 0.2, (-100, -40, 40, 100, 180)), (VIOLETA, 6, 0.95, 0.19, (-75, 0, 75, 150, -150)), (CIANO2, 9, 0.8, 0.13, (-60, 60, 180))):
        a, b = Vector(linha[i0]), Vector(linha[i0 + 1])
        t = (b - a).normalized()
        costas = Vector((0, -t.z, t.y))  # para trás e para baixo da curva
        for ang in lados:
            fora = costas * math.cos(math.radians(ang)) + Vector((1, 0, 0)) * math.sin(math.radians(ang))
            labareda(q, "Rabo", cor, tuple(a + fora * (rs[i0] - g * 0.8)), tuple(t + fora * 0.26), comp, g, vira=tuple(fora), curva=0.2, n=6, material="")
    # o anel de planeta, em volta da barriga: duas faixas, uma lua e três estrelas, para se ver que gira
    m.junta("Aro", (0, 1.38, -0.08), (0, 0, 1))
    incl = 19
    eixo = Vector((0, math.sin(math.radians(incl)), math.cos(math.radians(incl))))
    ax, _, dn = axes(tuple(eixo))
    cc = Vector((0, 1.38, -0.08))
    n = 26

    def roda_(r, e):
        return [tuple(cc + (ax * math.cos(a) + dn * math.sin(a)) * r + eixo * e) for a in (2 * math.pi * i / n for i in range(n))]
    dentro = [[tuple(cc + (ax * math.cos(a) + dn * math.sin(a)) * 0.97) for a in (2 * math.pi * i / n for i in range(n))]] * 2
    for cor, mat, r0, r1 in ((CIANO2, "Neon", 0.8, 0.88), (ROSADO, "", 0.91, 1.14)):
        meio = [[tuple(cc + (ax * math.cos(a) + dn * math.sin(a)) * (r0 + r1) / 2) for a in (2 * math.pi * i / n for i in range(n))]] * 2
        quadro = [roda_(r0, 0.0), roda_((r0 + r1) / 2, 0.03), roda_(r1, 0.0), roda_((r0 + r1) / 2, -0.03)]
        for a, b in zip(quadro, quadro[1:] + quadro[:1]):
            pele(q, "Aro", [a, b], cor, centros=meio, material=mat)
    luas = []
    for g, r in ((20, 0.17), (150, 0.1), (255, 0.125)):
        p = cc + (ax * math.cos(math.radians(g)) + dn * math.sin(math.radians(g))) * 1.03
        q.sphere("Aro", CIANO2, r, pos=tuple(p), segments=7, rings=4, material="Neon")
        luas.append((tuple(p), r))

    # ---- a cabeça de husky, de cara larga
    m.junta("Cabeca", (0, 1.98, -0.96))
    cz, abre = -1.12, (70, 20)
    cranio = [(1.94, 0.42, 0.37, 0.36), (2.08, 0.69, 0.51, 0.49), (2.3, 0.83, 0.58, 0.56), (2.6, 0.85, 0.6, 0.57), (2.9, 0.75, 0.61, 0.53), (3.1, 0.47, 0.46, 0.38)]
    pele(q, "Cabeca", [deitada(y, a, f, b, z=cz, n=16, e=2.5) for y, a, f, b in cranio], lambda i, k: LILAS if i < 1 or (i == 1 and k not in (6, 7, 8, 9)) else INDIGO,
        pontas=(None, (0, 3.2, cz - 0.03)))
    cara = casco(m, "Cabeca")
    for s in (-1, 1):  # uma bochecha fofa de cada lado, de uma mecha só
        b = Vector((s * 0.5, 2.27, cz + 0.02))
        mecha(q, "Cabeca", LILAS, [tuple(b), tuple(b + Vector((s * 0.29, -0.04, 0.03))), tuple(b + Vector((s * 0.49, -0.12, 0.09))),
            tuple(b + Vector((s * 0.63, -0.2, 0.16)))], [0.27, 0.27, 0.19, 0.08], [0.24, 0.22, 0.15, 0.06], (0.12 * s, 1, 0.2), n=8, ponta=0.6)
    fy = 2.1
    focinho = [em_pe(fy, z, a, cima, 0.09, n=14, eb=4.5) for z, a, cima in ((-1.44, 0.46, 0.27), (-1.65, 0.43, 0.25), (-1.86, 0.355, 0.215), (-2.03, 0.255, 0.17), (-2.13, 0.15, 0.11))]
    pele(q, "Cabeca", focinho, lambda i, k: TINTA if k in (0, 1, 12, 13) and i < 3 else LILAS, pontas=(None, (0, fy + 0.01, -2.18)))
    nariz(q, 2.265, -2.1, 0.15, luz=BRANCO, seg=10)
    q.sphere("Cabeca", TINTA, 1.0, pos=(0, 2.01, -1.54), scale=(0.3, 0.09, 0.12), segments=5, rings=3)
    boca_fechada(q, m, "Boca", "Cabeca", (0, 2.01, -1.48), 1.992, (-1.38, -1.6, -1.81, -1.97, -2.06), (0.36, 0.37, 0.305, 0.215, 0.125), (0.12, 0.135, 0.125, 0.1, 0.065), LILAS)
    # o sorriso de lado, com um dentinho para fora
    for s, pts in ((-1, ((0.44, 2.03), (0.52, 2.07), (0.57, 2.14))), (1, ((0.41, 2.01), (0.53, 2.05), (0.62, 2.15), (0.66, 2.28)))):
        grossa = (0.014, 0.027, 0.013) if s < 0 else (0.018, 0.037, 0.034, 0.013)
        q.tube("Cabeca", TINTA, [frente(cara, s * x, y, 0.012) for x, y in pts], grossa, segments=4, cap_rings=1)
    q.lathe("Cabeca", BRANCO, [(0.0, -0.125), (0.044, -0.03), (0.052, 0.05)], segments=7, pos=(0.175, 2.045, -2.055), rot=(3, 0, 5))
    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        olho(q, m, label, "Cabeca", cara, s * 0.36, 2.5, 0.25, 0.29, INDIGO, VIOLETA, olhar=(4, 6), leve=True, seg=18, fino=18, menina=0.84, pupila=0.68, aceso="Neon",
            ang=38, branco=BRANCO, abre=abre,
             brilho=((-0.31, 0.3, 0.37), (0.3, -0.38, 0.19)))
        sobe = 0.07 if s > 0 else 0.0
        sobrancelha(q, cara, LILAS, [(s * 0.2, 2.91 + sobe), (s * 0.38, 3.0 + sobe), (s * 0.56, 2.92 + sobe)], 0.1, fora=0.05, lisa=2)
    # as orelhas curtas e largas: uma em pé, a outra de pontinha dobrada
    for s, orelha, pts, larg, gross, ate in (
            (-1, "OrelhaE", [(0.45, 2.78, 0.08), (0.56, 3.04, 0.08), (0.64, 3.28, 0.06), (0.69, 3.45, 0.04), (0.71, 3.53, 0.03)], [0.3, 0.31, 0.24, 0.14, 0.07], [0.12, 0.11, 0.09, 0.065, 0.04], 3),
            (1, "OrelhaD", [(0.45, 2.78, 0.08), (0.56, 3.04, 0.08), (0.63, 3.24, 0.04), (0.67, 3.3, -0.1), (0.69, 3.19, -0.21), (0.7, 3.08, -0.24)],
                [0.3, 0.31, 0.25, 0.21, 0.15, 0.07], [0.12, 0.11, 0.09, 0.07, 0.06, 0.04], 2)):
        m.orelha(orelha, (s * 0.45, 2.78, cz + 0.08), (0, 0, 1), s * 12)
        folha(q, orelha, [(s * x, y, cz + z) for x, y, z in pts], larg, gross, (1, 0.1 * s, 0.15 * s), INDIGO, dentro=ROSADO, n=8, faixa=(0, ate))
    p, nn, _, _ = cara.ray_cast(Vector((0, 2.78, -9)), Vector((0, 0, 1)))
    estrela(q, "Cabeca", ESTRELA, tuple(p), tuple(nn), 0.16, fora=0.03)
    # o planetinha do pingente
    m.junta("Solto", (0, 1.72, -1.42))
    c = (0, 1.47, -1.58)
    q.sphere("Solto", ESTRELA, 0.17, pos=c, segments=9, rings=6)
    g = Q(q, c, (24, 0, 20), label="Solto")
    anel = [[(math.cos(a) * r, y, math.sin(a) * r) for a in (2 * math.pi * i / 12 for i in range(12))] for r, y in ((0.2, 0.0), (0.24, 0.018), (0.3, 0.0), (0.24, -0.018))]
    for a, b in zip(anel, anel[1:] + anel[:1]):
        pele(g, "Solto", [a, b], ROSADO, centros=[[(math.cos(v) * 0.24, 0, math.sin(v) * 0.24) for v in (2 * math.pi * i / 12 for i in range(12))]] * 2)
    PONTOS[nome] = {"boca": (0, 2.02, -2.07), "ombro": 1.75, "solto": ("Corpo", "X", 24), "aro": ("Corpo", tuple(round(v, 4) for v in eixo)), "palpebra": abre, "voa": (62, -58),
                    "bolas": {("Aro", "EE46B4"): [(tuple(cc + (ax * math.cos(a) + dn * math.sin(a)) * 1.03), 0.11) for a in (math.pi * i / 9 for i in range(18))], ("Aro", "37D3FF"): luas}}
    return m


# ------------------------------------------------------------------------------------------------------------------------- o biscoito de ouro
ASSADO, FORNO, GLACE = C("D9821C"), C("8F4611"), C("FFF2C4")


def volta_de_osso(recuo=0.0, bola=0.245, dx=0.43, dy=0.2, n=7):
    """O contorno do osso em (x, y), sentido anti-horário a partir do dente da ponta direita, `recuo` para dentro."""
    fim = math.degrees(math.asin(dy / bola))
    quarto = [(dx + bola * math.cos(math.radians(a)), dy + bola * math.sin(math.radians(a))) for a in (-fim + (136 + fim) * i / (n - 1) for i in range(n))]
    quarto.append((0.15, 0.29))  # o pescoço, já na curva
    alto = quarto + [(0.0, 0.268)] + [(-x, y) for x, y in reversed(quarto)]  # a metade de cima, da ponta direita à esquerda
    volta = alto + [(-x, -y) for x, y in alto[1:-1]]
    out = []
    for i, (x, y) in enumerate(volta):
        (ax, ay), (bx, by) = volta[i - 1], volta[(i + 1) % len(volta)]
        nx, ny = by - ay, ax - bx  # a normal, para fora
        k = recuo / math.hypot(nx, ny)
        out.append((x - nx * k, y - ny * k))
    return out


def biscoito_ouro():
    """O biscoito de ouro: um osso gordinho de beirada mais assada, os furinhos do forno e uma estrela de glacê em relevo, dos dois lados. A origem no meio, a cara para -Z."""
    m = Peca("BiscoitoOuro", 500, view=(-0.35, 0.3, -1.3))
    q = Q(m)
    perfil = [(0.105, 0.2), (0.032, 0.166), (0.0, 0.07)]  # (recuo, meia grossura): a cara estufada, a quina redonda e o lado
    aneis = [[(x, y, -z) for x, y in volta_de_osso(r)] for r, z in perfil] + [[(x, y, z) for x, y in volta_de_osso(r)] for r, z in reversed(perfil)]
    meio = [(0, 0, 0)] * 2
    pele(q, "Biscoito", aneis[1:5], ASSADO, centros=[(0, 0, 0)] * 4)
    for s, par in ((-1, aneis[:2]), (1, aneis[-2:][::-1])):
        pele(q, "Biscoito", par[::-1], OURO, pontas=(None, (0, 0, s * 0.224)), centros=meio, material="Metal")
        pontas = [((0.262 if i % 2 == 0 else 0.138) * math.sin(math.pi * i / 5), (0.262 if i % 2 == 0 else 0.138) * math.cos(math.pi * i / 5) - 0.014) for i in range(10)]
        pele(q, "Biscoito", [[(x * k, y * k, s * z) for x, y in pontas] for k, z in ((1.0, 0.14), (0.86, 0.27))], GLACE, pontas=(None, (0, 0, s * 0.305)), centros=meio)
        for x, y in ((-0.49, 0.235), (0.49, 0.235), (-0.49, -0.235), (0.49, -0.235)):
            furo = [(x + 0.044 * math.cos(2 * math.pi * i / 5), y + 0.044 * math.sin(2 * math.pi * i / 5), s * 0.211) for i in range(5)]
            pele(q, "Biscoito", [furo], FORNO, pontas=(None, (x, y, s * 0.213)), centros=[(x, y, 0)])
    macio(q, [p for v in aneis for p in v])
    return m


def build():
    return [cao_cristal(), cao_anjo(), cao_dragao(), cao_carneiro(), cao_galaxia(), biscoito_ouro()]


if __name__ == "__main__":
    lp.run(build)
