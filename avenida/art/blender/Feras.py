"""As feras: os cinco visuais raros do cachorro da casa (Guardas da casa), que a pessoa troca por biscoito de ouro. O mesmo contrato dos cinco do Caes.py
(origem no chão, no meio das patas; focinho para -Z; E = esquerda DELE, -X; as mesmas juntas e os mesmos sentidos), e mais três rótulos.

  CaoCristal     atarracado e forte, azul-gelo: uma serra de cristais nas costas e um cacho deles na ponta do rabo, olho ciano aceso
  CaoAnjo        fofo, branco e creme, todo em cachos: asas de pena em camadas, auréola solta em cima da cabeça, cara de santo que apronta
  CaoDragao      esguio e comprido, roxo de barriga laranja: asa de morcego, dois chifres, espinhos na espinha, o rabo em chama e uma brasa na boca
  CaoCarneiro    o maior: lã de grafite, dois chifres de carneiro enormes, o peitoral e as ponteiras de ouro
  CaoGalaxia     raposa da noite: estrelinhas pelo corpo, um anel de planeta em volta da barriga e um rabo de cometa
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
from Caes import BOCA, BRANCO, LINGUA, OURO, PONTOS, TINTA, Cao, boca_fechada, calota, capuz, casco, deitada, em_pe, folha, frente, olho, pata, pele, sobrancelha  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Peca, Q, voltas  # noqa: E402

LIMITE = 3900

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


def mecha(q, label, cor, pts, larg, gross, lado, n=6, ponta=0.35, liso=0):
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
    pele(q, label, aneis, cor, pontas=(None, fim))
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
    pele(q, "Cabeca", [deitada(y, a, f, b, z=cz) for y, a, f, b in cranio], lambda i, k: NEVE if i < 1 or (i == 1 and k not in (7, 8)) or (i == 2 and k in (1, 2, 3, 12, 13, 14)) else GELO, pontas=((0, 1.62, cz), (0, 2.89, cz)))
    cara = casco(m, "Cabeca")
    # o topete de cristal
    for i, (x, z, comp, r, abre) in enumerate(((0.0, -1.34, 0.86, 0.165, 0.0), (-0.24, -1.26, 0.6, 0.125, -0.5), (0.24, -1.26, 0.6, 0.125, 0.5))):
        gema(q, "Cabeca", em_cima(cara, x, z), (abre, 1, 0.3), comp, r, ANIL, CIANO, giro=0.5 + i, material="")
    # os tufos de gelo na bochecha
    for s in (-1, 1):
        for y, z, comp, cai, g in ((2.35, -1.2, 0.46, 0.14, 0.2), (2.11, -1.26, 0.58, -0.08, 0.22), (1.88, -1.34, 0.46, -0.26, 0.19)):
            b = Vector((s * 0.76, y, z))
            mecha(q, "Cabeca", NEVE, [tuple(b), tuple(b + Vector((s * comp * 0.55, cai * 0.3, 0.1))), tuple(b + Vector((s * comp * 0.9, cai * 0.8, 0.3)))], [g, g * 0.92, g * 0.5], [g * 0.8, g * 0.7, g * 0.34], (0, 1, 0), ponta=0.75)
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
        bola = olho(q, m, label, "Cabeca", cara, s * 0.41, 2.32, 0.24, 0.25, GELO, CIANO, olhar=(-s * 4, 0), leve=True, seg=13, branco=TINTA, menina=0.86, pupila=0.5, aceso="Neon", luz=NEVE)
        capuz(q, "Cabeca", GELO, bola)
        sobrancelha(q, cara, ANIL, [(s * 0.13, 2.42), (s * 0.41, 2.6), (s * 0.73, 2.65)], 0.105, fora=0.06, lisa=1)
        orelha = "OrelhaE" if s < 0 else "OrelhaD"
        m.orelha(orelha, (s * 0.56, 2.6, cz + 0.05), (0, 0, 1), s * 12)
        folha(q, orelha, [(s * 0.54, 2.5, cz + 0.05), (s * 0.65, 2.8, cz + 0.05), (s * 0.74, 3.1, cz + 0.02), (s * 0.77, 3.3, cz - 0.01), (s * 0.775, 3.36, cz - 0.02)], [0.29, 0.29, 0.18, 0.07, 0.03], [0.12, 0.11, 0.085, 0.05, 0.025],
              (1, 0.1 * s, 0.15 * s), GELO, dentro=ANIL, n=8, faixa=(0, 3))
    PONTOS[nome] = {"boca": (0, 1.78, -2.26), "ombro": 1.75, "solto": ("Corpo", "X", 25)}
    gema(q, "Solto", (0, 1.52, -1.36), (0, -1, -0.42), 0.52, 0.15, CIANO, CIANO, material="Neon")
    return m


def build():
    return [cao_cristal()]


if __name__ == "__main__":
    lp.run(build)
