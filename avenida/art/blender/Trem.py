"""O EXPRESSO COCHILO (THE SNOOZE EXPRESS): a maria-fumaça que pegou no sono no deserto e nunca mais saiu. As medidas que o mapa também usa
(o piso, a porta, o vão entre os vagões, os pontos do farol e do apito) moram no trem.json, que o builder/trem.py lê.

Frame de cada peça: a Pivot no chão (na areia), no meio dela; -Z é a frente do trem (a locomotiva puxa para lá), -X o lado da rua. Nada disso
anda: quem corre atravessa o trem de ponta a ponta, pelo meio, num corredor de 4,5.

  TremLoco                          a máquina: caldeira, tanques com o nome (uma malha por idioma), cabine que se atravessa e a trava de roda amarela
                                    que a polícia botou (estacionou aqui faz cem anos)
  TremPalpebra                      o farol único: a lente e a pálpebra de ferro meio fechada (Palpebra gira)
  TremTouca                         a touca de dormir na chaminé (pula inteira quando ele acorda)
  TremCorreio, TremCorreioDentro    o vagão-correio: o envelopão na parede; escaninho, sacos, gaiolas e o pombo-correio
  TremRestaurante(Dentro)           o vagão-restaurante, com a saída do meio: toldos e a chaminé de chapéu de cozinheiro; mesinhas, balcão e o cacto garçom
  TremLeito(Dentro)                 o vagão-dormitório: a lua e o varal de pijamas; beliches com tatus roncando
  TremCarga                         o vagão de carga, aberto: caixotes, feno e a tampa de trás caída, que virou rampa
  TremPassagem, TremPorta           a chapa com os gradis entre dois vagões, e a porta de correr (desenhada aberta: as folhas moram na parede)
  TremTrilho, TremDuna              o caminho: 20 studs de trilho com dormentes, e a areia que o vento encostou
  TremTatu                          o condutor: o tatu mascarado de quepe, dormindo no degrau
  TremZ                             o "Z" de vapor que sai da chaminé (só na tela)

O que a tela lê pelo rótulo:
  Casca_    o que é do lado de fora e do teto: some para quem está dentro, se a câmera ficar do lado de fora (como casinha de boneca)
  PontaA_, PontaB_   por dentro, a parede da ponta da frente e a de trás: somem quando ficam entre a câmera e quem corre
  PortaE_, PortaD_   as folhas da porta; Corpo_, Cabeca_, Bolha_: o condutor (a bolha do ronco estoura quando ele pula)
  Vidro_    transparente (Alpha_Vidro)
  Luz_      as lâmpadas de dentro (neon): piscam quando o trem acorda
Por dentro, a parede, o piso e o teto têm só a face de dentro: a câmera passa por trás deles e continua vendo quem corre.

Rodar: python3 avenida/art/blender/build_all.py Trem"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
import Letras3D as L  # noqa: E402
from CasaDentroB import GLASS, NEON, Cena  # noqa: E402  (o Model com um frame dentro do outro e as faces de um lado só)
from mathutils import Vector  # noqa: E402

with open(os.path.join(HERE, "trem.json"), encoding="utf-8") as _f:
    MEDIDAS = json.load(_f)
PISO, DENTRO, FORA, PAREDE, CUME = (MEDIDAS[k] for k in ("piso", "dentro", "fora", "parede", "cume"))
PORTA_W, PORTA_H = MEDIDAS["porta"]
LOCO, VAGAO = MEDIDAS["loco"], MEDIDAS["vagao"]

LOCO_TRIS, VAGAO_TRIS, TATU_TRIS, TRILHO_TRIS, MEXE_TRIS = 6000, 3500, 2500, 800, 900  # o contrato (o vagão: por fora e por dentro, juntos)
FOLGA = 1.45  # como desenhado, antes de o lighten tirar as faces que ninguém vê

C = lp.rgb
INK, FERRO, FERRO_L = C(40, 42, 58), C(62, 70, 94), C(96, 108, 136)  # o ferro (nada de preto puro)
CREME, OURO, AREIA = C(250, 232, 194), C(240, 180, 66), C(238, 146, 66)
VERDE, VERDE_D = C(34, 120, 112), C(24, 88, 88)  # a máquina
VINHO, VINHO_D = C(172, 48, 62), C(128, 36, 54)
BRANCO, VIDRO, AMARELO = C(255, 250, 238), C(150, 214, 226), C(255, 208, 48)
MADEIRA, MADEIRA_L, MADEIRA_D = C(170, 108, 64), C(214, 156, 98), C(116, 70, 48)
LUZ = C(255, 220, 140)
CIMA, BAIXO = (0, 1, 0), (0, -1, 0)


LISO = math.radians(75)  # viradas mais abertas que isto saem redondas; o resto (a quina de uma tábua, o canto de uma caixa) fica vivo


class Peca(Cena):
    def realize(self):
        objetos = super().realize()
        for o in objetos:
            arredonda(o.data)
        return objetos

    def anel_xy(self, label, cor, pos, r0, r1, seg, toward=(0, 0, 1)):
        """A argola chapada em pé, de frente para toward."""
        ang = [2 * math.pi * k / seg for k in range(seg + 1)]
        a, b = ([(pos[0] + r * math.cos(t), pos[1] + r * math.sin(t), pos[2]) for t in ang] for r in (r0, r1))
        self.fita(label, cor, a, b, toward)


def arredonda(mesh):
    """O sombreado redondo com poucos triângulos: em cada canto, a normal é a média das faces que viram pouco (LISO), pesada pela área e pelo
    ângulo de cada uma. A face grande manda: ela continua reta e o chanfro em volta vira uma beirada redonda; a bolinha de oito lados fica lisa."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    normais = {}
    for v in bm.verts:
        dono = {f.index: f.index for f in v.link_faces}  # as faces do mesmo lado de uma quina viva formam um grupo

        def acha(i):
            while dono[i] != i:
                i = dono[i]
            return i

        for e in v.link_edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(math.pi) <= LISO:
                f, g = e.link_faces
                dono[acha(f.index)] = acha(g.index)
        soma = {}
        for canto in v.link_loops:
            f = canto.face
            soma[acha(f.index)] = soma.get(acha(f.index), Vector()) + f.normal * (f.calc_area() * canto.calc_angle())
        for f in v.link_faces:
            n = soma[acha(f.index)]
            normais[(f.index, v.index)] = tuple(n.normalized() if n.length > 1e-12 else f.normal)
    bm.free()
    mesh.normals_split_custom_set([normais[(p.index, mesh.loops[k].vertex_index)] for p in mesh.polygons for k in p.loop_indices])


def mix(a, b, t):
    return tuple(round(p + (q - p) * t) for p, q in zip(a, b))


# ------------------------------------------------------------------------------------------------- as formas do vagão
def arco_teto(meia, y0, y1, n=10):
    """Os pontos (x, y) do teto curvo, de um lado ao outro."""
    h = y1 - y0
    raio = (meia * meia + h * h) / (2 * h)
    t0 = math.asin(meia / raio)
    return [(raio * math.sin(t0 * (2 * k / n - 1)), y1 - raio + raio * math.cos(t0 * (2 * k / n - 1))) for k in range(n + 1)]


def vao(u, meia, base, topo, raio, n=3):
    """O contorno de um vão de cantos de cima redondos, do pé esquerdo ao pé direito."""
    esq = [(u - meia + raio - raio * math.cos(math.pi / 2 * k / n), topo - raio + raio * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]
    return [(u - meia, base)] + esq + [(2 * u - a, b) for a, b in reversed(esq)] + [(u + meia, base)]


def por_fora(s, x=FORA):
    """A parede do lado s vista de fora: (u, v, w) = (para a direita, para cima, para dentro da parede)."""
    return (lambda u, v, w: (s * (x - w), v, -s * u)), (s, 0, 0)


def por_dentro(s, x=DENTRO):
    """A mesma parede vista do corredor."""
    return (lambda u, v, w: (s * (x + w), v, s * u)), (-s, 0, 0)


def ponta(s, z, dentro=False):
    """A parede da ponta s (-1 a da frente) em z: vista de fora do vagão ou, com dentro, do corredor."""
    k = -s if dentro else s
    return (lambda u, v, w: (k * u, v, z - k * w)), (0, 0, k)


def parede(m, label, cor, u0, u1, v0, v1, vaos, face, **mat):
    """A chapa de parede com vãos (contornos do vao, da esquerda para a direita), só a cara dela."""
    to3, olha = face
    polys, esq, costura = [], u0, []
    for q in vaos:
        a, b = q[0][0], q[-1][0]
        polys.append([(esq, v0), (a, v0), (a, q[0][1]), (a, q[1][1]), (a, v1), (esq, v1)] + costura[::-1])
        costura = [(b, q[-1][1]), (b, q[-2][1])]
        if q[0][1] > v0:
            polys.append([(a, v0), (b, v0), (b, q[-1][1]), (a, q[0][1])])
        polys += [[p, r, (r[0], v1), (p[0], v1)] for p, r in zip(q[1:-1], q[2:-1]) if r[0] - p[0] > 1e-6]
        esq = b
    polys.append([(esq, v0), (u1, v0), (u1, v1), (esq, v1)] + costura[::-1])
    polys = [[p for k, p in enumerate(poly) if p != poly[k - 1]] for poly in polys]
    m.cru(label, cor, [[to3(u, v, 0) for u, v in poly] for poly in polys], olha, **mat)


def moldura(m, label, cor, pts, face, larg=0.42, sai=0.2, fechada=True, tiras=2):
    """A moldura gordinha em volta de um contorno: sobe da beira do vão e desce na parede (2 triângulos por ponto em cada tira)."""
    to3, olha = face
    n = len(pts)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    lado = 1 if area > 0 else -1
    perfil = ((-0.04, 0.02), (larg * 0.42, sai), (larg, 0.0)) if tiras == 2 else ((-0.02, sai), (larg, 0.0))
    linhas = [[] for _ in perfil]
    for k in range(n):
        a, b = pts[k - 1] if fechada or k else pts[k], pts[(k + 1) % n] if fechada or k < n - 1 else pts[k]
        d0, d1 = (Vector(pts[k]) - Vector(a)), (Vector(b) - Vector(pts[k]))
        d0, d1 = (d0 if d0.length > 1e-6 else d1).normalized(), (d1 if d1.length > 1e-6 else d0).normalized()
        t = (d0 + d1).normalized()
        fora = Vector((t.y, -t.x)) * lado / max(0.6, t.dot(d0))
        for linha, (o, h) in zip(linhas, perfil):
            p = Vector(pts[k]) + fora * o
            linha.append(to3(p.x, p.y, -h))
    if fechada:
        linhas = [q + q[:1] for q in linhas]
    m.cru(label, cor, [[a, b, d, c] for x, y in zip(linhas, linhas[1:]) for a, b, c, d in zip(x, x[1:], y, y[1:])], olha)


def vidro(m, pts, face, funda=0.0, brilho=True, label="Vidro"):
    to3, olha = face
    m.cru(label, VIDRO, [[to3(u, v, funda) for u, v in pts]], olha, **GLASS)
    if brilho:  # a risca clara do vidro
        a, b = min(p[0] for p in pts), max(p[0] for p in pts)
        c, d = min(p[1] for p in pts), max(p[1] for p in pts)
        w, h = b - a, d - c
        risca = [(a + 0.12 * w, c + 0.08 * h), (a + 0.3 * w, c + 0.08 * h), (a + 0.5 * w, c + 0.42 * h), (a + 0.32 * w, c + 0.42 * h)]
        m.cru(label, BRANCO, [[to3(u, v, funda - 0.02) for u, v in risca]], olha, **GLASS)


def friso(m, label, cor, u0, u1, v, face, alt=0.4, sai=0.2):
    """O friso deitado ao longo da parede: três tiras, redondinho."""
    to3, olha = face
    perfil = [(-alt / 2, 0.0), (-alt * 0.26, sai), (alt * 0.26, sai), (alt / 2, 0.0)]
    a, b = ([to3(u, v + q, -h) for q, h in perfil] for u in (u0, u1))
    m.fita(label, cor, a, b, lambda q: Vector(olha) * 3 + Vector((0, q.y - v, 0)))


def almofada(m, label, cor, u0, u1, v0, v1, face, sai=0.12, b=0.22):
    """O painel saltado: a cara e as quatro beiras chanfradas (10 triângulos)."""
    to3, olha = face
    o = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    f = [(u0 + b, v0 + b), (u1 - b, v0 + b), (u1 - b, v1 - b), (u0 + b, v1 - b)]
    m.cru(label, cor, [[to3(*p, -sai) for p in f]] + [[to3(*o[i], 0), to3(*o[(i + 1) % 4], 0), to3(*f[(i + 1) % 4], -sai), to3(*f[i], -sai)] for i in range(4)], olha)


def desenho(m, label, cor, pts, face, sai=0.05, **mat):
    """Um desenho chapado na parede (contorno u, v)."""
    to3, olha = face
    m.cru(label, cor, [[to3(u, v, -sai) for u, v in pts]], olha, weld=0, **mat)


def cinta(m, label, cor, r, larg, sai, pos=(0, 0, 0), axis="Z", seg=16, a0=0.0, a1=360.0, tiras=2, **mat):
    """A cinta de metal em volta de um cano: um cordão (duas tiras) ou uma chapa de beirada chanfrada (três). O ângulo 0 é +X, 90 é para cima."""
    ang = [math.radians(a0 + (a1 - a0) * k / seg) for k in range(seg + 1)]
    ponto = {"Z": lambda c, q, w: (c, q, w), "X": lambda c, q, w: (w, q, c), "Y": lambda c, q, w: (c, w, q)}[axis]
    perfil = ((-larg / 2, 0.0), (0.0, sai), (larg / 2, 0.0)) if tiras == 2 else ((-larg / 2, 0.0), (-larg * 0.26, sai), (larg * 0.26, sai), (larg / 2, 0.0))
    linhas = []
    for w, h in perfil:
        linhas.append([tuple(Vector(pos) + Vector(ponto((r + h) * math.cos(t), (r + h) * math.sin(t), w))) for t in ang])
    eixo = Vector(ponto(0, 0, 1))
    for x, y in zip(linhas, linhas[1:]):
        m.fita(label, cor, x, y, lambda q: (q - Vector(pos)) - eixo * (q - Vector(pos)).dot(eixo), **mat)


def batente(m, label, cor, pts, face, f0=0.0, f1=0.5, base=True):
    """A grossura da parede em volta do vão."""
    to3, _ = face
    us, vs = [p[0] for p in pts], [p[1] for p in pts]
    meio = Vector(to3((min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2, (f0 + f1) / 2))
    q = pts + pts[:1] if base else pts
    m.fita(label, cor, [to3(u, v, f0) for u, v in q], [to3(u, v, f1) for u, v in q], lambda c: meio - c)


def persiana(m, label, cores, u, meia, topo, raio, desce, face, funda=0.12, passo=2):
    """A cortininha meio fechada: de fora, a janela parece um olho com sono (a barra de baixo faz barriga e a franja são os cílios)."""
    to3, olha = face
    arco = vao(u, meia, 0, topo, raio, passo)[1:-1]
    m.cru(label, cores[0], [[to3(a, b, funda) for a, b in arco]], olha)
    n = 6
    linha = [(u - meia + 2 * meia * k / n, topo - desce - 0.34 * math.sin(math.pi * k / n)) for k in range(n + 1)]
    m.cru(label, cores[1], [[to3(a, b, funda) for a, b in [arco[0], arco[-1]] + linha[::-1]]], olha)
    m.fita(label, cores[2], [to3(a, b + 0.12, funda - 0.05) for a, b in linha], [to3(a, b - 0.1, funda - 0.05) for a, b in linha], olha)
    cil = [linha[k] for k in (1, 2, 3, 4, 5)]
    m.cru(label, cores[2], [[to3(a - 0.12, b - 0.1, funda - 0.04), to3(a + 0.12, b - 0.1, funda - 0.04), to3(a + 0.24 * (a - u) / meia, b - 0.5, funda - 0.04)] for a, b in cil], olha)


def listras(m, label, cor, u0, u1, v0, v1, face, passo=1.5, larg=0.55, pula=(), sai=0.03):
    """O papel de parede de listras: pula os vãos (u, meia largura)."""
    to3, olha = face
    n = round((u1 - u0) / passo)
    for k in range(n):
        u = u0 + (u1 - u0) * (k + 0.5) / n
        if all(abs(u - a) > b + larg / 2 for a, b in pula):
            m.cru(label, cor, [[to3(u - larg / 2, v0, -sai), to3(u + larg / 2, v0, -sai), to3(u + larg / 2, v1, -sai), to3(u - larg / 2, v1, -sai)]], olha, weld=0)


def telhado(m, label, comp, cor, beira, ripas, cor_ripa, meia=FORA + 0.55, z=0.0):
    """O teto curvo com a beirada redonda, as ripas atravessadas e a tampa das duas pontas."""
    linha = [(-meia + 0.12, PAREDE - 0.5)] + arco_teto(meia, PAREDE, CUME, 8) + [(meia - 0.12, PAREDE - 0.5)]
    a, b = ([(x, y, z + s * comp / 2) for x, y in linha] for s in (-1, 1))
    centro = Vector((0, PAREDE - 6, 0))
    m.fita(label, cor, a, b, lambda q: Vector((q.x, q.y - centro.y, 0)))
    for s in (-1, 1):
        fora = [(x, y, z + s * comp / 2) for x, y in linha]
        ins = [(x * 0.93, y - 0.42, z + s * comp / 2) for x, y in linha]
        m.fita(label, beira, fora, ins, (0, 0, s))
        m.fita(label, beira, ins, [(p[0], p[1], p[2] - s * 0.6) for p in ins], lambda q: Vector((-q.x, centro.y - q.y, 0)))
    for zr in ripas:
        arc = arco_teto(meia + 0.02, PAREDE, CUME, 8)
        perfil = ((-0.36, 0.0), (0.0, 0.26), (0.36, 0.0))
        linhas = []
        for dz, h in perfil:
            linhas.append([(x * (1 + h / meia), y + h, z + zr + dz) for x, y in arc])
        for p, q in zip(linhas, linhas[1:]):
            m.fita(label, cor_ripa, p, q, lambda c: Vector((c.x, c.y - centro.y, (c.z - z - zr) * 4)))


def roda(m, label, x, y, z, raio, cor, aro, seg=10, raios=0):
    """A roda de ferro vista de fora, só a parte que a areia não come: o aro saltado, o miolo e, na grande, os raios e o contrapeso."""
    s = 1 if x > 0 else -1
    a0 = math.degrees(math.asin(max(-1.0, min(1.0, (-0.3 - y) / raio))))
    ang = [math.radians(a0 + (180 - 2 * a0) * k / seg) for k in range(seg + 1)]

    def p(r, t, w):
        return (x + s * w, y + r * math.sin(t), z - s * r * math.cos(t))

    linhas = [[p(raio * r, t, w) for t in ang] for r, w in ((0.79, 0.0), (0.8, 0.26), (0.96, 0.26), (1.0, 0.1), (1.0, -0.3))]
    m.fita(label, aro, linhas[1], linhas[2], (s, 0, 0))
    m.fita(label, aro, linhas[2], linhas[3], (s, 0, 0))
    if raios:
        m.fita(label, aro, linhas[3], linhas[4], lambda q: (0, q.y - y, q.z - z))
    if not raios:
        m.cru(label, cor, [[p(raio * 0.82, t, 0.08) for t in ang]], (s, 0, 0))
    else:
        for k in range(raios):
            t = math.radians(a0 * 0.4 + (180 - 0.8 * a0) * (k + 0.5) / raios)
            larg = 0.085 * raio
            c, q = math.cos(t), math.sin(t)
            f = lambda r, d, w: (x + s * w, y + r * q + d * c, z - s * (r * c - d * q))  # noqa: E731
            m.cru(label, aro, [[f(0.2 * raio, -larg, 0.2), f(0.81 * raio, -larg, 0.2), f(0.81 * raio, larg, 0.2), f(0.2 * raio, larg, 0.2)]], (s, 0, 0))
        arco = [math.radians(100 + 60 * k / 4) for k in range(5)]
        m.cru(label, cor, [[p(0.81 * raio, t, 0.24) for t in arco] + [p(0.42 * raio, arco[-1], 0.24), p(0.42 * raio, arco[0], 0.24)]], (s, 0, 0))
        m.cru(label, INK, [[p(raio * 0.82, t, -0.02) for t in ang]], (s, 0, 0))
    if raios:
        with m.em((x, y, z), (0, 0, -90 * s)):
            m.lathe(label, cor, [(raio * 0.3, 0.0), (raio * 0.24, 0.4), (0.0, 0.46)], segments=6)
    else:
        m.cru(label, OURO, [[(x + s * 0.3, y + raio * 0.32 * math.cos(math.pi * k / 3), z + raio * 0.32 * math.sin(math.pi * k / 3)) for k in range(6)]], (s, 0, 0))


def chassi(m, comp, cor=FERRO, label="Baixo"):
    """O que fica embaixo do vagão: a viga dos dois lados, a mola e as rodas, com a areia pela metade."""
    for s in (-1, 1):
        m.barra(label, cor, (0.8, 0.9, comp), pos=(s * (FORA - 0.4), PISO - 0.45, 0), r=0.2)
        for z in (-comp / 2 + 5.4, comp / 2 - 5.4):
            for dz in (-2.0, 2.0):
                roda(m, label, s * (FORA - 0.45), 0.25, z + dz, 1.62, FERRO_L, INK, seg=8)
            m.barra(label, cor, (0.4, 0.6, 2.2), pos=(s * (FORA - 0.2), 0.95, z), r=0.14)


def lua(m, label, cor, u, v, r, face, sai=0.16, n=13):
    """A lua minguante em relevo: a cara e a beirada."""
    fora = [(u + r * math.cos(math.radians(a)), v + r * math.sin(math.radians(a))) for a in [55 + 250 * k / n for k in range(n + 1)]]
    c, q = 0.52 * r, 0.80 * r
    dentro = [(u + c + q * math.cos(math.radians(a)), v + q * math.sin(math.radians(a))) for a in [285 - 210 * k / n for k in range(n + 1)]]
    relevo(m, label, cor, fora, dentro, face, sai)


def relevo(m, label, cor, fora, dentro, face, sai=0.16, **mat):
    """A faixa saltada entre duas linhas de pontos do mesmo tamanho (a segunda percorrida ao contrário), com a beirada em volta."""
    to3, olha = face
    volta = dentro[::-1]
    m.fita(label, cor, [to3(u, v, -sai) for u, v in fora], [to3(u, v, -sai) for u, v in volta], olha, **mat)
    laco = fora + dentro
    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(laco, laco[1:] + laco[:1]))
    for p, q in zip(laco, laco[1:] + laco[:1]):
        d = (Vector(q) - Vector(p)) * (1 if area > 0 else -1)
        a, b, c = Vector(to3(p[0] + d.y, p[1] - d.x, 0)) - Vector(to3(p[0], p[1], 0)), to3(*p, -sai), to3(*q, -sai)
        m.cru(label, cor, [[b, c, to3(*q, 0), to3(*p, 0)]], a, **mat)


def letra_z(m, label, cor, u, v, t, face, sai=0.16):
    """O Z do ronco, gordinho, com o meio no ponto (u, v)."""
    a, g = t / 2, t * 0.27
    pts = [(-a, a), (a, a), (a, a - g), (-a + g * 1.35, -a + g), (a, -a + g), (a, -a), (-a, -a), (-a, -a + g), (a - g * 1.35, a - g), (-a, a - g)]
    to3, olha = face
    p = [(u + x, v + y) for x, y in pts]
    m.cru(label, cor, [[to3(*p[i], -sai) for i in q] for q in ((0, 1, 2, 8, 9), (2, 3, 7, 8), (3, 4, 5, 6, 7))], olha, weld=0)
    for i in range(10):
        q, r = Vector(p[i]), Vector(p[(i + 1) % 10])
        d = r - q
        fora = Vector(to3(q.x + d.y * -1, q.y + d.x, 0)) - Vector(to3(q.x, q.y, 0))
        m.cru(label, cor, [[to3(*q, -sai), to3(*r, -sai), to3(*r, 0), to3(*q, 0)]], fora)


# ------------------------------------------------------------------------------------------------- a máquina
EIXO, CALDEIRA = 7.3, 2.95  # a altura do meio da caldeira e o raio dela
CAB0, CAB1 = MEDIDAS["cabine"]
DEG0, DEG1 = MEDIDAS["degrau_loco"]


def degraus(m, label, s, z0, z1, cor, espelho, x=FORA):
    """Os dois degraus de madeira do lado s, da areia até o piso."""
    for k, y in enumerate((PISO * 2 / 3, PISO / 3)):
        larg = 1.35
        m.barra(label, cor, (larg + 0.1, 0.3, z1 - z0), pos=(s * (x + larg * (k + 0.5)), y - 0.15, (z0 + z1) / 2), r=0.1)
        m.box(label, espelho, (0.16, y - 0.2, z1 - z0 - 0.5), pos=(s * (x + larg * (k + 1) - 0.24), (y - 0.3) / 2, (z0 + z1) / 2))


def frente(m):
    """O limpa-trilhos, a viga da frente, a porta da fumaça e a chaminé de balão."""
    topo = [(-3.9, 2.75, -13.9), (0.0, 2.75, -15.6), (3.9, 2.75, -13.9)]
    pe = [(-4.5, 0.3, -14.1), (0.0, 0.3, -18.0), (4.5, 0.3, -14.1)]
    ao = lambda q, t: tuple(Vector(q[0]).lerp(Vector(q[1]), t * 2) if t < 0.5 else Vector(q[1]).lerp(Vector(q[2]), t * 2 - 1))  # noqa: E731
    for k in range(9):
        t = (k + 0.5) / 9
        m.sweep("LimpaTrilho", VINHO, [ao(topo, t), ao(pe, t)], [0.27, 0.32], segments=5, caps=False)
    m.sweep("LimpaTrilho", VINHO, pe, 0.4, segments=6)
    m.sweep("LimpaTrilho", CREME, topo, 0.32, segments=5)
    m.rb("Viga", VINHO, (9.2, 1.7, 0.9), (0, 3.45, -13.5), r=0.24)
    m.cru("Friso", CREME, [[(-4.2, 3.15, -13.97), (4.2, 3.15, -13.97), (4.2, 3.75, -13.97), (-4.2, 3.75, -13.97)]], (0, 0, -1))
    for s in (-1, 1):
        m.lathe("Ouro", OURO, [(0.42, 0.0), (0.42, 0.45), (0.74, 0.55), (0.0, 0.85)], pos=(s * 3.3, 3.45, -13.9), rot=(-90, 0, 0), segments=9)
    # a caixa da fumaça e a porta redonda
    m.cylinder("Fumaca", FERRO, 4.7, CALDEIRA + 0.24, pos=(0, EIXO, -11.0), axis="Z", segments=20)
    cinta(m, "Ouro", OURO, CALDEIRA - 0.02, 0.5, 0.42, pos=(0, EIXO, -13.3), seg=20)
    m.lathe("Porta", FERRO_L, [(2.62, 0.0), (2.5, 0.3), (1.4, 0.75), (0.0, 0.9)], pos=(0, EIXO, -13.3), rot=(-90, 0, 0), segments=16)
    for v in (-0.95, 0.95):  # as duas dobradiças, de um lado só
        m.box("Porta", INK, (2.9, 0.34, 0.2), pos=(1.05, EIXO + v, -13.98), rot=(0, 9, 0), bevel=0.08)
    m.lathe("Ouro", OURO, [(0.5, 0.0), (0.4, 0.34), (0.2, 0.7), (0.0, 0.76)], pos=(0, EIXO, -14.1), rot=(-90, 0, 0), segments=8)
    for a in (35, 155, 275):
        r = math.radians(a)
        m.box("Ouro", OURO, (0.95, 0.2, 0.2), pos=(0.5 * math.cos(r), EIXO + 0.5 * math.sin(r), -14.64), rot=(0, 0, a))
    # a chaminé de balão
    cx, cy, cz = MEDIDAS["chamine"]
    m.lathe("Chamine", FERRO, [(1.55, -5.2), (1.1, -4.6), (0.98, -3.2), (2.0, -1.7), (2.16, -1.1), (1.64, -0.2), (1.2, 0.0)], pos=(cx, cy, cz), segments=16)
    cinta(m, "Ouro", OURO, 2.06, 0.46, 0.22, pos=(cx, cy - 1.3, cz), axis="Y", seg=16)
    cinta(m, "Ouro", OURO, 1.06, 0.36, 0.2, pos=(cx, cy - 4.45, cz), axis="Y", seg=12)
    # o suporte do farol (o farol de verdade é a TremPalpebra)
    fx, fy, fz = MEDIDAS["farol"]
    m.rb("Fumaca", FERRO, (1.5, 0.7, 1.9), (0, fy - 1.75, fz + 1.55), r=0.2)


def caldeira(m):
    """A caldeira verde com as cintas douradas, o domo, o apito, o sino e os canos."""
    m.cylinder("Caldeira", VERDE, 14.7, CALDEIRA, pos=(0, EIXO, -1.25), axis="Z", segments=20)
    for z in (-8.5, -3.9, 0.9, 5.7):
        cinta(m, "Ouro", OURO, CALDEIRA - 0.02, 0.5, 0.16, pos=(0, EIXO, z), seg=8, a0=18, a1=162)
    m.lathe("Ouro", OURO, [(1.75, 0.0), (1.58, 0.5), (1.5, 1.6), (1.0, 2.4), (0.0, 2.7)], pos=(0, EIXO + CALDEIRA - 0.45, -1.7), segments=13)
    m.lathe("Caldeira", VERDE_D, [(1.5, 0.0), (1.38, 0.45), (1.38, 1.1), (1.0, 1.55), (0.0, 1.72)], pos=(0, EIXO + CALDEIRA - 0.4, 3.9), segments=12)
    # o apito: três canudos de latão
    ax, ay, az = MEDIDAS["apito"]
    for dx, h in ((-0.42, 1.5), (0.0, 2.0), (0.42, 1.2)):
        m.lathe("Ouro", OURO, [(0.13, -2.9), (0.13, -0.4 - h * 0.5), (0.24, -0.3 - h * 0.5), (0.2, h * 0.5 - 0.1)], pos=(ax + dx, ay, az), segments=5)
    # o sino, no cavalete
    with m.em((0, EIXO + CALDEIRA - 0.1, -6.2)):
        for s in (-1, 1):
            m.sweep("Porta", FERRO_L, [(s * 1.0, 0.0, 0), (s * 1.05, 1.1, 0), (s * 0.55, 1.95, 0)], 0.15, segments=5, caps=False)
        m.cylinder("Porta", FERRO_L, 1.3, 0.16, pos=(0, 1.95, 0), axis="X", segments=6)
        m.lathe("Ouro", OURO, [(0.0, 1.85), (0.38, 1.66), (0.54, 0.95), (0.86, 0.5), (0.6, 0.5)], segments=9)
    for s in (-1, 1):  # o corrimão
        m.sweep("Ouro", OURO, [(s * 2.75, EIXO + 1.9, -12.6), (s * 2.75, EIXO + 1.9, 6.2)], 0.12, segments=5, caps=False)


def tanques(m):
    """Os dois tanques de água do lado da caldeira, com o nome do trem, e a passarela em cima das rodas."""
    z0, z1, y0, y1 = -7.6, 5.9, 3.75, 8.35
    for s in (-1, 1):
        pts = lp.rounded_outline([(z0, y0), (z1, y0), (z1, y1), (z0 + 1.7, y1), (z0, y1 - 1.5)], [0.5, 0.4, 0.4, 0.6, 0.6], 2)
        m.slab("Tanque", VERDE, pts, 2.0, pos=(s * 3.95, 0, 0), plane="ZY", bevel=0.24, segments=1)
        face = por_fora(s, 4.95)
        k = -s
        moldura(m, "Friso", OURO, [(k * a, b) for a, b in lp.rounded_outline([(z0 + 0.65, y0 + 0.6), (z1 - 0.6, y0 + 0.6), (z1 - 0.6, y1 - 0.6), (z0 + 2.0, y1 - 0.6), (z0 + 0.65, y1 - 1.75)], 0.35, 1)],
                face, larg=0.2, sai=0.1)
        m.barra("Passarela", VINHO, (2.5, 0.4, 19.4), pos=(s * 4.1, 3.55, -3.4), r=0.14)
        m.lathe("Ouro", OURO, [(0.62, -0.05), (0.56, 0.3), (0.16, 0.42), (0.0, 0.62)], pos=(s * 3.9, y1, -4.6), segments=8)  # a tampa da água


def rodas(m):
    """As três rodas grandes de cada lado, a biela, o cilindro do vapor e a trava amarela da polícia."""
    zs = (-5.4, -0.4, 4.6)
    for s in (-1, 1):
        for z in zs:
            roda(m, "Roda", s * 4.3, 1.0, z, 2.35, VINHO, CREME, seg=12, raios=7)
        m.barra("Biela", FERRO_L, (0.26, 0.6, 11.2), pos=(s * 4.86, 1.75, -0.4), r=0.12)
        for z in zs:
            m.lathe("Ouro", OURO, [(0.44, 0.0), (0.0, 0.3)], pos=(s * 4.95, 1.75, z), rot=(0, 0, -90 * s), segments=7)
        m.sweep("Biela", FERRO_L, [(s * 5.0, 1.75, -0.4), (s * 5.0, 2.1, -9.2)], 0.2, segments=5, caps=False)
        m.lathe("Cilindro", VERDE_D, [(0.0, -1.9), (1.05, -1.75), (1.25, -1.5), (1.25, 1.7)], pos=(s * 4.35, 2.1, -10.9), rot=(90, 0, 0), segments=12)
        for z in (-12.1, -9.6):
            cinta(m, "Ouro", OURO, 1.24, 0.46, 0.18, pos=(s * 4.35, 2.1, z), seg=12)
    # a trava de roda: ele está mal estacionado faz cem anos
    with m.em((-4.75, 1.0, 4.6), (0, -90, 0)):  # +Z para fora, na rua
        m.barra("Trava", AMARELO, (5.6, 0.7, 0.6), pos=(0, 0.95, 0.35), r=0.2, rot=(0, 0, -14), axis="X")
        for u, v in ((-2.55, 1.6), (2.5, 0.35)):
            m.rb("Trava", AMARELO, (0.6, 1.3, 1.0), pos=(u, v, 0.05), r=0.18, rot=(0, 0, -14))
        m.cylinder("Placa", BRANCO, 0.24, 1.42, pos=(0, 1.0, 0.72), axis="Z", segments=16)
        cinta(m, "Trava", VINHO, 1.1, 0.3, 0.36, pos=(0, 1.0, 0.76), seg=14)
        m.anel_xy("Trava", VINHO, (0, 1.0, 0.86), 1.12, 1.4, 14)
        m.box("Trava", VINHO, (2.5, 0.34, 0.16), pos=(0, 1.0, 0.88), rot=(0, 0, 45))


def nome_do_trem(m):
    """O nome no tanque do lado da rua, em letra de estação antiga (uma malha por idioma); do outro lado, a lua e o ronco, que não precisam
    de idioma."""
    m.separate("NomePt")
    m.separate("NomeEn")
    for lingua, linhas in (("Pt", (("EXPRESSO", 1.1, 6.95, 8.2), ("Cochilo", 2.1, 5.2, 11.0))), ("En", (("THE SNOOZE", 1.1, 6.95, 9.4), ("Express", 2.1, 5.2, 10.8)))):
        for i, (texto, alt, v, larg) in enumerate(linhas):
            L.nome(m, "Nome" + lingua, texto, "Shrikhand-Regular" if i else "LilitaOne-Regular", alt, pos=(-0.55 if i else -0.2, v, 4.95), cor=OURO if i else CREME,
                   largura=larg, fundo=0.16, bisel=0.0, frente=L.OLHA_X, tol=0.06, espaco=1.05)
    face = por_fora(1, 4.95)
    lua(m, "Friso", CREME, 3.4, 6.05, 1.5, face)
    for u, v, t in ((0.9, 5.4, 1.0), (-0.9, 6.0, 1.35), (-3.2, 6.6, 1.75)):
        letra_z(m, "Ouro", OURO, u, v, t, face)


def cabine(m):
    """A cabine que se atravessa: a porta do vagão atrás, uma saída com degraus de cada lado e a boca da fornalha na frente."""
    comp, meio = CAB1 - CAB0, (CAB0 + CAB1) / 2
    ent = (DEG0 + DEG1) / 2
    for s in (-1, 1):
        for face, ini, cor, lab in ((por_fora(s), -s, VERDE, "Casca"), (por_dentro(s), s, CREME, "Cabine")):
            us = sorted((ini * CAB0, ini * CAB1))
            jan = vao(ini * (CAB0 + 2.75), 1.45, 6.1, 9.5, 0.9, 5)
            ent_ = vao(ini * ent, PORTA_W / 2, PISO, PISO + PORTA_H, 1.1, 5)
            parede(m, lab, cor, *us, PISO, PAREDE, sorted((jan, ent_), key=lambda q: q[0][0]), face)
            tiras = 2 if lab == "Casca" else 1
            moldura(m, lab, OURO if lab == "Casca" else MADEIRA, jan, face, 0.4, 0.2, tiras=tiras)
            moldura(m, lab, OURO if lab == "Casca" else MADEIRA, ent_, face, 0.4, 0.2, fechada=False, tiras=tiras)
            if lab == "Casca":
                batente(m, lab, CREME, jan, face)
                batente(m, lab, CREME, ent_, face, base=False)
        almofada(m, "Casca", VERDE_D, *sorted((-s * (CAB0 + 0.7), -s * (CAB0 + 4.7))), 2.6, 5.3, por_fora(s))
        friso(m, "Casca", CREME, *sorted((-s * CAB0, -s * CAB1)), 10.45, por_fora(s), 0.5, 0.16)
        m.barra("Baixo", VINHO, (0.8, 0.9, comp), pos=(s * (FORA - 0.35), PISO - 0.45, meio), r=0.2)
        degraus(m, "Baixo", s, CAB0 + 1.2 if s < 0 else DEG0, DEG1, MADEIRA_L, MADEIRA_D)
        for z in (CAB0, CAB1):  # os cantos redondos
            quina(m, "Casca", CREME, s * FORA, z, s, -1 if z < meio else 1)
    # a parede da frente (com a caldeira atravessando) e a de trás, com a porta
    porta = vao(0, PORTA_W / 2, PISO, PISO + PORTA_H, 1.1, 5)
    batente(m, "Casca", CREME, porta, ponta(1, CAB1), f1=0.4, base=False)
    for z, s in ((CAB0, -1), (CAB1, 1)):
        for dentro in (False, True):
            q = z + (0.4 if s < 0 else -0.4) if dentro else z
            face = ponta(s, q, dentro)
            meia = DENTRO if dentro else FORA
            parede(m, "Cabine" if dentro else "Casca", CREME if dentro else VERDE, -meia, meia, PISO, PAREDE, [porta] if s > 0 else [], face)
            to3, olha = face
            arc = arco_teto(meia, PAREDE, CUME - 0.3, 6)
            m.cru("Cabine" if dentro else "Casca", CREME if dentro else VERDE, [[to3(u, v, 0) for u, v in arc]], olha)
            if s > 0:
                moldura(m, "Cabine" if dentro else "Casca", MADEIRA if dentro else OURO, porta, face, 0.4, 0.2, fechada=False, tiras=1)
    telhado(m, "Casca", comp + 1.5, VINHO, CREME, (-3.6, 0.0, 3.6), VINHO_D, z=meio - 0.1)
    arc = arco_teto(DENTRO, PAREDE, CUME - 0.4, 6)
    m.fita("Cabine", MADEIRA, [(x, y, CAB0 + 0.4) for x, y in arc], [(x, y, CAB1 - 0.4) for x, y in arc], BAIXO)
    m.cru("Piso", MADEIRA, [[(-FORA, PISO, CAB0), (FORA, PISO, CAB0), (FORA, PISO, CAB1), (-FORA, PISO, CAB1)]], CIMA)
    for x in (-3.6, -2.4, -1.2, 0.0, 1.2, 2.4, 3.6):
        m.cru("Piso", MADEIRA_D, [[(x - 0.05, PISO + 0.02, CAB0 + 2.4), (x + 0.05, PISO + 0.02, CAB0 + 2.4), (x + 0.05, PISO + 0.02, CAB1), (x - 0.05, PISO + 0.02, CAB1)]], CIMA)
    # a boca da fornalha, com o fogo baixinho, e os relógios
    with m.em((0, 0, CAB0 + 0.4)):
        m.cylinder("Fornalha", FERRO, 1.3, 2.62, pos=(0, EIXO - 1.5, 0.65), axis="Z", segments=16)
        cinta(m, "Ouro", OURO, 2.6, 0.4, 0.2, pos=(0, EIXO - 1.5, 1.1), seg=14)
        boca = [(1.15 * math.cos(math.radians(a)), 4.2 + 1.15 * math.sin(math.radians(a))) for a in range(0, 181, 30)] + [(-1.15, 3.5), (1.15, 3.5)]
        m.cru("Brasa", C(255, 140, 50), [[(x, y, 1.36) for x, y in boca]], (0, 0, 1), **NEON)
        m.sweep("Fornalha", FERRO_L, [(x, y, 1.4) for x, y in boca + boca[:1]], 0.2, segments=4, caps=False)
        for x, y, r in ((-1.15, 7.0, 0.62), (0.0, 7.35, 0.5), (1.1, 6.95, 0.62)):
            m.cylinder("Relogio", CREME, 0.24, r, pos=(x, y, 1.4), axis="Z", segments=11)
            cinta(m, "Ouro", OURO, r - 0.04, 0.2, 0.14, pos=(x, y, 1.52), seg=11)
            m.box("Relogio", VINHO, (0.1, r * 0.8, 0.05), pos=(x + 0.12, y + 0.1, 1.55), rot=(0, 0, -40))
        # o café do maquinista, esquentando em cima da fornalha
        m.lathe("Bule", VINHO, [(0.62, 0.0), (0.72, 0.3), (0.5, 1.0), (0.34, 1.18), (0.1, 1.3), (0.0, 1.46)], pos=(2.75, 6.45, 1.0), segments=11)
        m.sweep("Bule", VINHO, [(3.3, 6.75, 1.0), (3.72, 7.0, 1.0), (3.92, 7.5, 1.0)], [0.2, 0.14, 0.1], segments=5)
        m.barra("Fornalha", FERRO, (2.4, 0.3, 1.9), (2.9, 6.3, 0.95), r=0.1)


def loco():
    m = Peca("TremLoco", limit=round(LOCO_TRIS * FOLGA), view=(-1.25, 0.42, -0.95))
    m.separate("Casca")
    m.separate("Brasa")
    frente(m)
    caldeira(m)
    tanques(m)
    rodas(m)
    nome_do_trem(m)
    cabine(m)
    m.barra("Baixo", FERRO, (6.4, 1.4, 19.0), pos=(0, 2.4, -4.0), r=0.3)
    m.pivot()
    return m


def palpebra():
    """O farol único, dormindo: o balde, a lente redonda e a pálpebra de ferro meio fechada (Palpebra gira em volta dos dois parafusos do
    lado). Pivot no meio da lente."""
    m = Peca("TremPalpebra", limit=MEXE_TRIS, view=(-0.7, 0.25, -1.3))
    m.lathe("Balde", FERRO, [(0.0, 2.5), (0.85, 2.3), (1.3, 1.7), (1.5, 0.35), (1.5, 0.0)], rot=(90, 0, 0), segments=14)
    m.lathe("Ouro", OURO, [(1.5, 0.42), (1.84, 0.3), (1.84, 0.0), (1.5, -0.12)], rot=(90, 0, 0), segments=14)
    m.separate("Lente")
    m.dome("Lente", C(255, 236, 176), 1.52, 1.4, pos=(0, 0, 0.02), rot=(-90, 0, 0), segments=14, rings=4)
    m.spin("Palpebra", (0, 0, 0), (1, 0, 0))
    r, n, k = 1.72, 12, 5
    linhas = []
    for j in range(k + 1):
        e = math.radians(4 + 104 * j / k)  # da beirada (quase no meio da lente) até lá atrás
        linhas.append([(r * math.cos(math.pi * i / n), r * math.sin(math.pi * i / n) * math.sin(e), -r * math.sin(math.pi * i / n) * math.cos(e)) for i in range(n + 1)])
    for q, t in zip(linhas, linhas[1:]):
        m.fita("Palpebra", VERDE, q, t, lambda c: c)
    m.sweep("Palpebra", CREME, linhas[0], 0.15, segments=5)
    for s in (-1, 1):
        m.cylinder("Palpebra", OURO, 0.5, 0.36, pos=(s * 1.86, 0, 0), axis="X", segments=8, bevel=0.08)
    m.pivot()
    return m


def touca():
    """A touca de dormir listrada, caída para trás, com o pompom. Pivot na boca da chaminé."""
    m = Peca("TremTouca", limit=MEXE_TRIS, view=(-1.4, 0.4, -0.5))
    pontos = [((0.0, 0.0, 0.0), 1.74), ((0.0, 0.65, 0.02), 1.76), ((0.0, 1.3, 0.14), 1.68), ((-0.04, 1.95, 0.44), 1.52), ((-0.12, 2.5, 0.98), 1.32), ((-0.26, 2.82, 1.7), 1.1),
              ((-0.46, 2.84, 2.5), 0.9), ((-0.7, 2.56, 3.25), 0.7), ((-0.92, 2.02, 3.85), 0.5), ((-1.1, 1.3, 4.25), 0.3)]
    n, aneis = 12, []
    for k, (c, r) in enumerate(pontos):
        c = Vector(c)
        t = (Vector(pontos[min(k + 1, len(pontos) - 1)][0]) - Vector(pontos[max(k - 1, 0)][0])).normalized()
        lado = Vector((1, 0, 0)) - t * t.x
        lado.normalize()
        frente_ = t.cross(lado)
        aneis.append((c, [tuple(c + r * (math.cos(2 * math.pi * i / n) * lado + math.sin(2 * math.pi * i / n) * frente_)) for i in range(n + 1)]))
    for k in range(len(aneis) - 1):
        meio = (aneis[k][0] + aneis[k + 1][0]) / 2
        m.fita("Touca", VINHO if k % 2 else CREME, aneis[k][1], aneis[k + 1][1], lambda q: q - meio)
    m.torus("Barra", CREME, 1.72, 0.46, pos=(0, 0.12, 0), segments=14, tube_segments=5)
    m.sphere("Barra", CREME, 0.8, pos=(-1.16, 0.75, 4.4), segments=9, rings=6)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o que os vagões fechados dividem
ARCO, ARCO_P = 5, 3  # os passos do canto redondo de um vão grande e de uma janelinha
PORTA = vao(0, PORTA_W / 2, PISO, PISO + PORTA_H, 1.1, ARCO)
LADO0, LADO1 = MEDIDAS["porta_lado"]
SAIDA = vao(0, LADO1, PISO, PISO + PORTA_H, 1.1, ARCO)
FIM = VAGAO / 2 - 0.4  # a face de dentro das paredes das pontas


def jan(z, meia=1.5, base=5.4, topo=9.0, raio=1.1):
    """Uma janela: o meio, a meia largura, a base, o topo e o canto redondo."""
    return z, meia, base, topo, raio


def passos(j):
    return ARCO if j[4] > 0.8 else ARCO_P


def pranchas(m, label, cor, face, pula, passo=1.63, y0=PISO + 0.6, y1=10.0):
    """As tábuas em pé da parede de fora: um risco fundo entre uma e outra, pulando (u, meia largura) dos vãos e dos enfeites."""
    n = round(VAGAO / passo)
    for k in range(1, n):
        u = -VAGAO / 2 + VAGAO * k / n
        if all(abs(u - a) > b for a, b in pula):
            desenho(m, label, cor, [(u - 0.06, y0), (u + 0.06, y0), (u + 0.06, y1), (u - 0.06, y1)], face, 0.03)


def quina(m, label, cor, x, z, sx, sz, r=0.62, y0=PISO, y1=PAREDE, sai=0.09, n=4):
    """A cantoneira redonda da quina do vagão: abraça a ponta das duas paredes."""
    linha = [(x + sx * sai, z - sz * (r + 0.35)), (x + sx * sai, z - sz * r)]
    linha += [(x + sx * sai - sx * r * (1 - math.sin(math.pi / 2 * (1 - k / n))), z + sz * sai - sz * r * (1 - math.sin(math.pi / 2 * k / n))) for k in range(1, n)]
    linha += [(x - sx * r, z + sz * sai), (x - sx * (r + 0.35), z + sz * sai)]
    m.fita(label, cor, [(a, y0, b) for a, b in linha], [(a, y1, b) for a, b in linha], (sx, 0, sz))


def casco(m, cor, cor_d, telha, telha_d, janelas, cortina, sono, porta_rua=False, faixa=CREME, andar=None, pula=(), painel=True):
    """O vagão visto de fora. janelas: {-1: [jan...], 1: [jan...]}; cortina: as três cores da cortininha; sono: o quanto cada uma desceu (cada
    olho dorme de um jeito); porta_rua: a saída do meio, no lado da rua; andar: a altura que separa duas fileiras de janela."""
    meio = VAGAO / 2
    m.separate("Casca")
    for s in (-1, 1):
        face = por_fora(s)
        saida = porta_rua and s < 0
        vaos = [(-s * j[0], j, vao(-s * j[0], *j[1:], passos(j))) for j in janelas[s]]
        faixas = [(PISO, PAREDE)] if andar is None else [(PISO, andar), (andar, PAREDE)]
        for v0, v1 in faixas:
            dele = [(u, q) for u, j, q in vaos if v0 <= j[2] < v1] + ([(0, SAIDA)] if saida else [])
            parede(m, "Casca", cor, -meio, meio, v0, v1, [q for _, q in sorted(dele, key=lambda q: q[0])], face)
        for k, (u, j, q) in enumerate(vaos):
            batente(m, "Casca", CREME, q, face)
            moldura(m, "Casca", OURO, q, face, 0.4, 0.22, tiras=1)
            persiana(m, "Casca", cortina, u, j[1], j[3], j[4], sono[(k + 2 * (s > 0)) % len(sono)] * (j[3] - j[2]), face, passo=passos(j))
            vidro(m, q, face, 0.3)
            friso(m, "Casca", CREME, u - j[1] - 0.5, u + j[1] + 0.5, j[2] - 0.5, face, 0.34, 0.42)
            if painel:
                almofada(m, "Casca", cor_d, u - j[1] - 0.35, u + j[1] + 0.35, 2.85, j[2] - 0.95, face)
        fecha = [(u, j[1] + 0.5) for u, j, _ in vaos] + list(pula) + ([(0, LADO1 + 0.6)] if saida else [])
        pranchas(m, "Casca", cor_d, face, fecha)
        for u0, u1 in ([(-meio, LADO0 - 0.4), (LADO1 + 0.4, meio)] if saida else [(-meio, meio)]):
            friso(m, "Casca", OURO, u0, u1, PISO + 0.3, face, 0.6, 0.16)
        friso(m, "Casca", faixa, -meio, meio, 10.42, face, 0.8, 0.14)
        if saida:
            batente(m, "Casca", CREME, SAIDA, face, base=False)
            moldura(m, "Casca", OURO, SAIDA, face, 0.42, 0.24, fechada=False)
        for z in (-1, 1):
            quina(m, "Casca", faixa, s * FORA, z * meio, s, z)
        face = ponta(s, s * meio)
        parede(m, "Casca", cor, -FORA, FORA, PISO, PAREDE, [PORTA], face)
        m.cru("Casca", cor, [[face[0](u, v, 0) for u, v in arco_teto(FORA, PAREDE, CUME - 0.3, 6)]], face[1])
        batente(m, "Casca", CREME, PORTA, face, f1=0.4, base=False)
        moldura(m, "Casca", OURO, PORTA, face, 0.42, 0.22, fechada=False, tiras=1)
    telhado(m, "Casca", VAGAO + 1.0, telha, CREME, (-9.6, 0.0, 9.6), telha_d)
    chassi(m, VAGAO)


FIO, BULBO = C(255, 190, 96), C(255, 236, 196)


def lampada(m, z, y=11.0):
    """A lâmpada antiga do teto: o bocal de latão, o bulbo de vidro e, lá dentro, o fio aceso (Luz_: é ele que pisca quando o trem acorda)."""
    with m.em((0, y, z)):
        m.lathe("Lustre", OURO, [(0.28, -0.04), (0.35, 0.3), (0.14, 0.56), (0.11, 1.5)], segments=8)
        m.lathe("Bulbo", BULBO, [(0.0, -1.06), (0.38, -0.92), (0.56, -0.52), (0.26, 0.04)], segments=11, **GLASS)
        m.sweep("Luz", FIO, [(-0.16, 0.0, 0), (-0.27, -0.56, 0), (-0.12, -0.36, 0), (0.0, -0.66, 0), (0.12, -0.36, 0), (0.27, -0.56, 0), (0.16, 0.0, 0)], 0.045, segments=3, caps=False, **NEON)


def tabua(m, label, cor, comp, prof, gros, pos, deitada=True):
    """A prateleira (deitada) ou a divisória (em pé) com a beirada da frente redonda, virada para -X. pos: o meio dela."""
    a, b, g = -prof / 2, prof / 2, gros / 2
    beira = [(b, -g), (b, g), (a + g, g), (a + g * 0.3, g * 0.7), (a, 0.0), (a + g * 0.3, -g * 0.7), (a + g, -g)]
    m.prism(label, cor, beira, comp, pos=pos, plane="XY" if deitada else "XZ")


def tampo(m, label, cor, tam, pos, raio=0.6, b=0.13):
    """O tampo de um balcão ou de uma mesa: os cantos redondos vistos de cima e a beirada macia. tam: (largura, grossura, comprimento)."""
    larg, gros, comp = tam

    def volta(e, y):
        u, v = larg / 2 - e, comp / 2 - e
        return [(x, y, z) for x, z in lp.rounded_outline([(-u, -v), (u, -v), (u, v), (-u, v)], raio - e, 3)]
    aneis = [volta(b, -gros / 2), volta(0, b - gros / 2), volta(0, gros / 2 - b), volta(b, gros / 2)]
    n = len(aneis[0])
    with m.em(pos):
        m.cru(label, cor, [aneis[0], aneis[-1]] + [[p[k], p[(k + 1) % n], q[(k + 1) % n], q[k]] for p, q in zip(aneis, aneis[1:]) for k in range(n)], lambda q: q)


def puxador(m, x, y, z, larg=0.8, sai=0.24):
    """A alça de latão da gaveta, virada para -X."""
    a = larg / 2
    m.sweep("Lustre", OURO, [(x, y, z - a), (x - sai, y, z - a * 0.72), (x - sai, y, z + a * 0.72), (x, y, z + a)], 0.075, segments=5, caps=False)


def miolo(m, papel, listra, madeira, madeira_d, tabua, tapete, borda, janelas, porta_rua=False, forro=CREME, luzes=(-7.4, 7.4), andar=None, lambri=5.0):
    """O vagão por dentro, só com a face de dentro: o lambri de madeira, o papel de parede, o forro com as ripas, o piso de tábua e a
    passadeira, que mostra o caminho de quem corre."""
    for s in (-1, 1):
        face = por_dentro(s)
        saida = porta_rua and s < 0
        vaos = [(s * j[0], j, vao(s * j[0], *j[1:], passos(j))) for j in janelas[s]]
        for v0, v1 in ([(lambri, PAREDE)] if andar is None else [(lambri, andar), (andar, PAREDE)]):
            dele = [(u, q) for u, j, q in vaos if v0 <= j[2] < v1] + ([(0, vao(0, LADO1, v0, PISO + PORTA_H, 1.1, ARCO))] if saida else [])
            parede(m, "Parede", papel, -FIM, FIM, v0, v1, [q for _, q in sorted(dele, key=lambda q: q[0])], face)
        pula = [(u, j[1] + 0.3) for u, j, _ in vaos] + ([(0, LADO1 + 0.4)] if saida else [])
        listras(m, "Parede", listra, -FIM, FIM, lambri + 0.2, PAREDE - 0.1, face, 1.5, 0.5, pula)
        for u0, u1 in ([(-FIM, LADO0), (LADO1, FIM)] if saida else [(-FIM, FIM)]):
            m.cru("Lambri", madeira, [[face[0](u0, PISO, 0), face[0](u1, PISO, 0), face[0](u1, lambri, 0), face[0](u0, lambri, 0)]], face[1])
            n = round((u1 - u0) / 1.5)
            for k in range(1, n):
                u = u0 + (u1 - u0) * k / n
                desenho(m, "Lambri", madeira_d, [(u - 0.05, PISO), (u + 0.05, PISO), (u + 0.05, lambri - 0.2), (u - 0.05, lambri - 0.2)], face, 0.03)
            friso(m, "Lambri", madeira_d, u0, u1, lambri, face, 0.42, 0.2)
        for u, j, q in vaos:
            moldura(m, "Lambri", madeira, q, face, 0.34, 0.14, tiras=1)
        if saida:
            moldura(m, "Lambri", madeira, SAIDA, face, 0.42, 0.18, fechada=False, tiras=1)
        face = ponta(s, s * FIM, dentro=True)
        fim = "PontaA" if s < 0 else "PontaB"  # sozinhas: a tela some com a da ponta quando a câmera fica atrás dela
        m.separate(fim)
        parede(m, fim, papel, -DENTRO, DENTRO, PISO, PAREDE, [PORTA], face)
        m.cru(fim, forro, [[face[0](u, v, 0) for u, v in arco_teto(DENTRO, PAREDE, CUME - 0.4, 6)]], face[1])
        moldura(m, fim, madeira, PORTA, face, 0.46, 0.2, fechada=False, tiras=1)
    arco = arco_teto(DENTRO, PAREDE, CUME - 0.4, 8)
    m.fita("Parede", forro, [(x, y, -FIM) for x, y in arco], [(x, y, FIM) for x, y in arco], BAIXO)
    for z in (-FIM + 0.4, -3.7, 3.7, FIM - 0.4):
        arc = arco_teto(DENTRO, PAREDE - 0.14, CUME - 0.54, 8)
        m.fita("Lambri", madeira, [(x, y, z - 0.3) for x, y in arc], [(x, y, z + 0.3) for x, y in arc], BAIXO)
    m.cru("Piso", tabua, [[(-DENTRO, PISO, -FIM), (DENTRO, PISO, -FIM), (DENTRO, PISO, FIM), (-DENTRO, PISO, FIM)]], CIMA)
    for x in (-3.4, -2.3, 2.3, 3.4):
        m.cru("Piso", madeira_d, [[(x - 0.05, PISO + 0.04, -FIM), (x + 0.05, PISO + 0.04, -FIM), (x + 0.05, PISO + 0.04, FIM), (x - 0.05, PISO + 0.04, FIM)]], CIMA)
    for cor, lar, comp, y in ((borda, 1.75, FIM - 0.6, 0.05), (tapete, 1.42, FIM - 1.0, 0.1)):
        m.cru("Piso", cor, [[(x, PISO + y, z) for x, z in lp.rounded_outline([(-lar, -comp), (lar, -comp), (lar, comp), (-lar, comp)], 0.5, 2)]], CIMA, weld=0)
    for z in luzes:
        lampada(m, z)


def carimbo(m, label, cor, u, v, r, face, sai):
    """A marca da casa no lacre: a pata de bicho."""
    for du, dv, q in ((0, -0.18, 0.4), (-0.46, 0.22, 0.17), (-0.17, 0.48, 0.18), (0.17, 0.48, 0.18), (0.46, 0.22, 0.17)):
        desenho(m, label, cor, [(u + r * (du + q * math.cos(math.pi * k / 3)), v + r * (dv + q * 0.9 * math.sin(math.pi * k / 3))) for k in range(6)], face, sai)


# ------------------------------------------------------------------------------------------------- o vagão-correio
CARTA = C(255, 246, 224)
BANDEIRA = (C(38, 148, 92), C(248, 196, 60), C(58, 108, 190))  # a beirada do envelope via aérea


def envelope(m, face, u, v, w, h):
    """O envelope via aérea, do tamanho da parede: a beirada de listras, a aba dobrada e o lacre com a pata."""
    to3, olha = face
    a, b = w / 2, h / 2
    laco = lp.rounded_outline([(u - a, v - b), (u + a, v - b), (u + a, v + b), (u - a, v + b)], 0.5, 2)
    m.cru("Casca", CARTA, [[to3(*p, -0.3) for p in laco]], olha, weld=0)
    m.fita("Casca", mix(CARTA, AREIA, 0.3), [to3(*p, 0.0) for p in laco + laco[:1]], [to3(*p, -0.3) for p in laco + laco[:1]],
           lambda q: q - Vector(to3(u, v, 0)))
    n = 9
    for k in range(n):
        for lado in (-1, 1):
            x = u - a + 0.55 + (w - 1.1) * (k + 0.5) / n
            y = v + lado * (b - 0.3)
            desenho(m, "Casca", BANDEIRA[k % 3], [(x - 0.4, y - 0.2), (x + 0.12, y - 0.2), (x + 0.4, y + 0.2), (x - 0.12, y + 0.2)], face, 0.33)
    for k in range(5):
        for lado in (-1, 1):
            x, y = u + lado * (a - 0.3), v - b + 0.75 + (h - 1.5) * (k + 0.5) / 5
            desenho(m, "Casca", BANDEIRA[(k + 1) % 3], [(x - 0.2, y - 0.4), (x + 0.2, y - 0.12), (x + 0.2, y + 0.4), (x - 0.2, y + 0.12)], face, 0.33)
    # a aba: um triângulo gordinho, com a dobra marcada
    p, q, r = (u - a + 0.75, v + b - 0.62), (u, v - 0.35), (u + a - 0.75, v + b - 0.62)
    m.cru("Casca", BRANCO, [[to3(*p, -0.36), to3(*q, -0.62), to3(*r, -0.36)]], olha, weld=0)
    sombra = mix(CARTA, C(150, 96, 66), 0.42)
    for x, y in ((p, q), (q, r)):
        d = (Vector(y) - Vector(x)).normalized() * 0.16
        n_ = (d.y, -d.x) if x is p else (d.y, -d.x)
        desenho(m, "Casca", sombra, [x, y, (y[0] + n_[0], y[1] + n_[1]), (x[0] + n_[0], x[1] + n_[1])], face, 0.35)
    with m.em(to3(u, v - 0.3, -0.56), (0, 90 if olha[0] > 0 else -90, 0)):
        m.lathe("Casca", VINHO, [(1.0, 0.0), (0.92, 0.24), (0.0, 0.24)], rot=(90, 0, 0), segments=12)
    carimbo(m, "Casca", CARTA, u, v - 0.32, 0.72, face, 0.82)


CORREIO_JAN = {-1: [jan(-9.9), jan(9.9)], 1: [jan(-9.9), jan(9.9)]}


def correio():
    m = Peca("TremCorreio", limit=round(VAGAO_TRIS * FOLGA), view=(-1.25, 0.42, -0.95))
    casco(m, VINHO, VINHO_D, VERDE, VERDE_D, CORREIO_JAN, (CREME, C(238, 206, 150), OURO), (.62, .46, .54, .7), pula=[(0, 5.0)])
    for s in (-1, 1):
        envelope(m, por_fora(s), 0, 6.35, 9.4, 6.3)
    # a encomenda que não coube: três caixas amarradas no teto
    for x, z, w, h, d, giro, cor, fita_ in ((-0.7, -4.8, 3.0, 2.0, 3.0, 8, MADEIRA_L, VINHO), (0.9, -1.6, 2.4, 1.5, 2.4, -14, C(232, 178, 112), VERDE), (0.2, 5.2, 3.4, 1.7, 2.6, 5, MADEIRA_L, BANDEIRA[2])):
        y = CUME + h / 2 - 0.12
        with m.em((x, y, z), (0, giro, 0)):
            m.barra("Casca", cor, (w, h, d), r=0.2)
            m.box("Casca", fita_, (w + 0.06, h + 0.06, 0.4))
            m.box("Casca", fita_, (0.4, h + 0.06, d + 0.06))
    m.pivot()
    return m


POMBO, POMBO_D, POMBO_L, POMBO_V = C(158, 166, 200), C(96, 104, 150), C(186, 194, 224), C(70, 196, 170)
BICO, ROSA = C(255, 200, 60), C(255, 140, 150)


def olho_fechado(m, label, cor, x, y, z, r, rot=(0, 0, 0), grosso=0.05):
    """O olho dormindo: a pálpebra é um sorriso para baixo com dois cílios. Olha para +Z."""
    with m.em((x, y, z), rot):
        arco = [(r * math.cos(math.radians(a)), r * 0.7 * math.sin(math.radians(a)), 0) for a in (200, 235, 270, 305, 340)]
        m.sweep(label, cor, arco, grosso, segments=3, caps=False)


def pombo_correio(m, pos, giro, s):
    """O pombo-correio mascarado, de quepe e bolsa, dormindo em pé. Olha para +Z."""
    g = "Pombo"
    with m.em(pos, (0, giro, 0), (s, s, s)):
        m.sphere(g, POMBO, 1.0, pos=(0, 0.9, -0.1), rot=(8, 0, 0), scale=(0.94, 0.9, 1.12), segments=13, rings=8)
        m.sphere(g, POMBO_V, 0.66, pos=(0, 1.62, 0.36), scale=(1.0, 0.8, 0.95), segments=11, rings=5)
        with m.em((0, 2.2, 0.5), (14, 0, 6)):  # a cabeça caída de sono
            m.sphere(g, POMBO_D, 0.74, segments=12, rings=7)
            m.sphere(g, INK, 0.77, pos=(0, 0.1, 0.03), scale=(1.0, 0.44, 1.0), segments=12, rings=5)
            for x in (-0.33, 0.33):
                m.sphere(g, POMBO_L, 0.25, pos=(x, 0.1, 0.63), scale=(1.0, 0.92, 0.5), segments=9, rings=4)
                olho_fechado(m, g, INK, x, 0.1, 0.78, 0.17, grosso=0.05)
            m.lathe(g, BICO, [(0.2, 0.0), (0.15, 0.24), (0.07, 0.44), (0.0, 0.5)], pos=(0, -0.2, 0.6), rot=(100, 0, 0), segments=8)
            m.lathe(g, C(54, 84, 150), [(0.66, 0.0), (0.62, 0.28), (0.84, 0.52), (0.74, 0.67), (0.0, 0.78)], pos=(0, 0.44, -0.08), rot=(-10, 0, 0), segments=14)  # o quepe
            m.sphere(g, INK, 0.62, pos=(0, 0.47, 0.42), rot=(14, 0, 0), scale=(1.0, 0.11, 1.0), segments=12, rings=3)
            m.box(g, OURO, (0.26, 0.26, 0.1), pos=(0, 0.76, 0.66), rot=(-10, 0, 45))
        for x in (-1, 1):  # as asas, dobradas
            m.sphere(g, POMBO_L, 0.72, pos=(0.82 * x, 0.98, -0.24), rot=(-14, 8 * x, 0), scale=(0.28, 0.72, 1.24), segments=9, rings=5)
        m.sphere(g, POMBO_D, 0.6, pos=(0, 0.7, -1.3), rot=(-10, 0, 0), scale=(0.8, 0.22, 1.1), segments=9, rings=3)
        m.sweep(g, MADEIRA_D, [(-0.7, 1.72, 0.3), (-0.3, 1.36, 0.86), (0.12, 1.1, 1.02), (0.56, 0.92, 0.82), (0.86, 0.86, 0.5)], 0.075, segments=4, caps=False)  # a bolsa
        m.rb(g, MADEIRA, (0.36, 0.64, 0.8), (0.98, 0.58, 0.34), r=0.13)


def olhinhos(m, label, x, y, z, r, olha=(0.2, 0.0)):
    """Dois olhos acordados no escuro, para +Z (chapados: só se vê de frente)."""
    def disco(cor, u, v, q, w, n):
        m.cru(label, cor, [[(u + q * math.cos(2 * math.pi * k / n), v + 1.12 * q * math.sin(2 * math.pi * k / n), z + w) for k in range(n)]], (0, 0, 1), weld=0)

    for s in (-1, 1):
        disco(BRANCO, x + s * r * 1.12, y, r, 0.03, 10)
        disco(INK, x + s * r * 1.12 + olha[0] * r, y + olha[1] * r, r * 0.52, 0.07, 7)


def correio_dentro():
    m = Peca("TremCorreioDentro", limit=round(VAGAO_TRIS * FOLGA), view=(-0.4, 0.6, -1.0))
    miolo(m, C(246, 222, 176), C(238, 206, 152), C(158, 74, 58), C(112, 48, 44), C(196, 138, 88), VERDE, OURO, CORREIO_JAN)
    # o escaninho: um buraco por bairro, com carta esperando faz cem anos
    x0, prof, cols, lins, cw, ch, y0 = DENTRO, 1.7, 5, 3, 1.8, 1.7, 3.55
    z0 = -cols * cw / 2
    xf = x0 - prof
    tampo(m, "Movel", MADEIRA, (prof + 0.4, 0.56, cols * cw + 0.8), (x0 - prof / 2 - 0.1, y0 + lins * ch + 0.3, 0), 0.7, 0.2)
    m.rb("Movel", MADEIRA, (prof + 0.3, y0 - PISO + 0.1, cols * cw + 0.6), (x0 - prof / 2 - 0.05, (y0 + PISO) / 2, 0), r=0.24)
    m.cru("Movel", MADEIRA_D, [[(x0 - 0.5, y0, z0), (x0 - 0.5, y0, -z0), (x0 - 0.5, y0 + lins * ch, -z0), (x0 - 0.5, y0 + lins * ch, z0)]], (-1, 0, 0))
    for k in range(cols + 1):
        tabua(m, "Movel", MADEIRA_L, lins * ch, prof - 0.5, 0.26, (xf + (prof - 0.5) / 2, y0 + lins * ch / 2, z0 + k * cw), deitada=False)
    for k in range(lins):
        tabua(m, "Movel", MADEIRA_L, cols * cw, prof - 0.44, 0.26, (xf + (prof - 0.44) / 2, y0 + k * ch + 0.04, 0))
    for k in range(3):  # os três gavetões
        almofada_x(m, "Movel", MADEIRA_L, -2.9 + 2.9 * k, 2.75, 2.5, 1.06, xf - 0.2)
        puxador(m, xf - 0.28, 2.8, -2.9 + 2.9 * k)
    rnd = random.Random(5)
    cores = (CARTA, C(255, 214, 196), C(190, 226, 220), C(255, 232, 150))
    for i in range(lins):
        for k in range(cols):
            if (i, k) == (1, 3):
                continue
            for j in range(1 + ((i + k) % 3 == 0)):
                z = z0 + (k + 0.5) * cw + (j - 0.5) * 0.6 + rnd.uniform(-0.12, 0.12)
                with m.em((xf + 0.42 + 0.1 * j, y0 + i * ch + 0.62, z), (rnd.uniform(-16, 16), 0, rnd.uniform(-7, 7))):
                    a, b, c = 0.5, 0.52, 0.08
                    m.cru("Carta", cores[(i * 2 + k + j) % 4], [[(-a, -b, q), (a, -b, q), (a, b, q), (-a, b, q)] for q in (-c, c)] + [[(-a, -b, -c), (-a, b, -c), (-a, b, c), (-a, -b, c)],
                          [(-a, b, -c), (a, b, -c), (a, b, c), (-a, b, c)]], lambda q: q)
    olhinhos_x(m, xf + 0.7, y0 + ch * 1.5, z0 + 3.5 * cw, 0.26)  # tem alguém no buraco vazio
    # o balcão de triagem, com o chefe dormindo em pé
    m.rb("Movel", MADEIRA, (2.0, 2.9, 8.0), (-3.55, PISO + 1.35, 0), r=0.34)
    tampo(m, "Movel", MADEIRA_L, (2.3, 0.42, 8.5), (-3.42, PISO + 2.82, 0))
    for k in range(3):
        almofada_x(m, "Movel", MADEIRA_L, -2.45 + 2.45 * k, 3.2, 2.0, 1.5, -2.53, -1)
    topo = PISO + 3.03
    pombo_correio(m, (-3.5, topo, -1.2), 78, 1.02)
    m.lathe("Lustre", OURO, [(0.46, 0.0), (0.44, 0.1), (0.34, 0.3), (0.12, 0.4), (0.11, 0.5), (0.0, 0.56)], pos=(-3.0, topo, 1.1), segments=12)  # a campainha
    with m.em((-3.6, topo, 2.7), (0, 8, 0)):  # a balança com o embrulho
        m.rb("Movel", VERDE, (1.3, 0.5, 1.5), (0, 0.25, 0), r=0.18)
        m.lathe("Lustre", OURO, [(0.14, 0.45), (0.14, 0.66), (0.86, 0.72), (0.9, 0.78), (0.86, 0.84), (0.0, 0.84)], segments=12)
        m.rb("Carta", C(224, 170, 108), (1.1, 0.95, 1.2), (0, 1.32, 0), r=0.12)
        m.box("Fita", VINHO, (1.14, 0.99, 0.22), pos=(0, 1.32, 0))
    # os sacos de carta e a gaiola da encomenda que se mexe
    saco(m, (3.35, PISO, 8.0), 1.12, C(214, 176, 124), VINHO, -80)
    saco(m, (3.4, PISO, 10.9), 0.98, C(196, 156, 108), VERDE, -105)
    with m.em((-3.35, PISO, 9.6)):
        for y in (0.12, 2.3):
            m.barra("Gaiola", FERRO_L, (2.0, 0.24, 2.4), pos=(0, y, 0), r=0.08)
        for z in (-1.1, -0.55, 0.0, 0.55, 1.1):
            m.cru("Gaiola", FERRO_L, [[(0.96, 0.2, z - 0.07), (0.96, 0.2, z + 0.07), (0.96, 2.2, z + 0.07), (0.96, 2.2, z - 0.07)]], (1, 0, 0))
        for x in (-0.9, -0.3, 0.32, 0.9):
            for z in (-1.14, 1.14):
                m.cru("Gaiola", FERRO_L, [[(x - 0.07, 0.2, z), (x + 0.07, 0.2, z), (x + 0.07, 2.2, z), (x - 0.07, 2.2, z)]], (0, 0, z))
        m.barra("Carta", C(224, 170, 108), (1.3, 1.4, 1.6), (-0.1, 0.92, 0), r=0.16)
        m.cru("Movel", MADEIRA_D, [[(0.57, 0.72, -0.5), (0.57, 0.72, 0.5), (0.57, 1.3, 0.5), (0.57, 1.3, -0.5)]], (1, 0, 0))
        m.barra("Fita", VERDE, (1.5, 0.8, 1.5), (0, 2.82, 0.1), r=0.16, rot=(0, 12, 0))
        olhinhos_x(m, 0.6, 1.02, 0, 0.21, 1)
    m.pivot()
    return m


def saco(m, pos, r, cor, laco, giro):
    """O saco gordo amarrado com a máscara de ladrão na barriga (o do CasaDentroB, mais leve)."""
    with m.em(pos, (0, giro, 0)):
        m.lathe("Saco", cor, [(0.8 * r, 0.0), (1.0 * r, 0.34 * r), (0.96 * r, 0.8 * r), (0.62 * r, 1.36 * r), (0.26 * r, 1.58 * r), (0.52 * r, 1.98 * r)], scale=(1, 1, 0.9), segments=9)
        m.cylinder("Fita", laco, 0.18 * r, 0.36 * r, pos=(0, 1.56 * r, 0), segments=7)
        mask = [(-0.5, 0.12), (-0.24, 0.2), (0.0, 0.1), (0.24, 0.2), (0.5, 0.12), (0.4, -0.16), (0.14, -0.14), (0.0, -0.02), (-0.14, -0.14), (-0.4, -0.16)]
        with m.em((0, 0.8 * r, 0.93 * r), (-6, 0, 0)):
            m.cru("Mascara", INK, [[(x * r, y * r, 0.06 * r) for x, y in mask]], (0, 0, 1), weld=0)
            for x in (-0.23, 0.23):  # dormindo também
                m.cru("Mascara", BRANCO, [[(x * r + 0.13 * r * math.cos(a), 0.04 * r + 0.06 * r * math.sin(a), 0.1 * r) for a in (0, -0.8, -1.57, -2.34, -3.14)]], (0, 0, 1), weld=0)


def almofada_x(m, label, cor, z, y, w, h, x, lado=1):
    """O painel saltado num móvel: lado = 1 o móvel da direita (olha para -X), -1 o da esquerda."""
    face = (lambda u, v, q: (x + lado * q, v, u)), (-lado, 0, 0)
    almofada(m, label, cor, z - w / 2, z + w / 2, y - h / 2, y + h / 2, face, 0.1, 0.16)


def olhinhos_x(m, x, y, z, r, lado=-1):
    """Os olhos no escuro, virados para o corredor."""
    with m.em((x, y, z), (0, 90 * lado, 0)):
        olhinhos(m, "Olho", 0, 0, 0, r)


def estrela(m, label, cor, u, v, r, face, sai=0.05, giro=0.0):
    """A estrela chapada de cinco pontas gordinhas."""
    pts = [(u + (r if k % 2 == 0 else r * 0.5) * math.sin(math.radians(giro) + math.pi * k / 5), v + (r if k % 2 == 0 else r * 0.5) * math.cos(math.radians(giro) + math.pi * k / 5))
           for k in range(10)]
    desenho(m, label, cor, pts, face, sai)


def toldo(m, label, cores, u, larg, y, face, sai=1.9, cai=1.0, n=7, aba=0.55):
    """O toldo de listras: cada listra desce da parede e termina numa aba redonda. As bochechas fecham dos lados."""
    to3, olha = face
    p = larg / n
    for k in range(n):
        a, b = u - larg / 2 + k * p, u - larg / 2 + (k + 1) * p
        cor = cores[k % 2]
        m.cru(label, cor, [[to3(a, y, 0), to3(b, y, 0), to3(b, y - cai, -sai), to3(a, y - cai, -sai)]], (olha[0], 2.0, olha[2]))
        m.cru(label, cor, [[to3(a, y - cai, -sai), to3(b, y - cai, -sai), to3(b, y - cai - aba * 0.6, -sai), to3((a + b) / 2, y - cai - aba, -sai), to3(a, y - cai - aba * 0.6, -sai)]], olha)
    for lado in (-1, 1):
        q = u + lado * larg / 2
        fora = Vector(to3(q + lado, y, 0)) - Vector(to3(q, y, 0))
        m.cru(label, cores[0], [[to3(q, y, 0), to3(q, y - cai, -sai), to3(q, y - cai, 0)]], fora)


# ------------------------------------------------------------------------------------------------- o vagão-restaurante
TURQ, TURQ_D, TOMATE, NATA = C(48, 168, 166), C(30, 122, 128), C(226, 76, 62), C(252, 240, 214)
REST_JAN = {-1: [jan(-8.4, 2.7, 5.4, 9.0, 0.9), jan(8.4, 2.7, 5.4, 9.0, 0.9)], 1: [jan(-8.4, 2.7, 5.4, 9.0, 0.9), jan(8.4, 2.7, 5.4, 9.0, 0.9)]}
CAFE, PAO = C(104, 62, 44), C(240, 194, 108)


def xicara(m, label, cor, cafe, pos, s, giro=0.0, pires=None):
    with m.em(pos, (0, giro, 0), (s, s, s)):
        m.lathe(label, pires or cor, [(0.4, 0.0), (0.7, 0.12), (0.0, 0.08)], segments=11)
        m.lathe(label, cor, [(0.26, 0.08), (0.42, 0.34), (0.46, 0.76), (0.36, 0.68)], segments=10)
        m.disco(label, cafe, (0, 0.67, 0), 0.39, 10)
        m.sweep(label, cor, [(0.42, 0.62, 0), (0.68, 0.6, 0), (0.7, 0.38, 0), (0.4, 0.28, 0)], 0.07, segments=4, caps=False)


def restaurante():
    m = Peca("TremRestaurante", limit=round(VAGAO_TRIS * FOLGA), view=(-1.25, 0.42, -0.95))
    casco(m, NATA, TURQ, VINHO, VINHO_D, REST_JAN, (NATA, TURQ, OURO), (.36, .52, .44, .3), porta_rua=True, faixa=TURQ, pula=[(0, 3.4)])
    for z in (-8.4, 8.4):
        for s in (-1, 1):
            toldo(m, "Casca", (TOMATE, BRANCO), -s * z, 6.6, 9.98, por_fora(s), n=9)
    degraus(m, "Baixo", -1, LADO0 - 0.3, LADO1 + 0.3, MADEIRA_L, MADEIRA_D)
    # o prato do dia, na parede de trás: garfo, faca e nada no meio
    face = por_fora(1)
    to3, olha = face
    with m.em(to3(0, 6.3, 0), (0, 0, -90)):
        m.lathe("Casca", TURQ_D, [(2.7, 0.0), (2.6, 0.24), (2.05, 0.18)], segments=18)
        m.disco("Casca", BRANCO, (0, 0.17, 0), 2.06, 18)
        m.disco("Casca", mix(NATA, TURQ, 0.25), (0, 0.22, 0), 1.3, 14)
    garfo = [(-0.16, -2.1), (0.16, -2.1), (0.14, 0.4), (0.5, 0.7), (0.5, 2.0), (0.3, 2.0), (0.26, 1.0), (0.1, 1.0), (0.1, 2.0), (-0.1, 2.0), (-0.1, 1.0), (-0.26, 1.0), (-0.3, 2.0), (-0.5, 2.0), (-0.5, 0.7), (-0.14, 0.4)]
    faca = [(-0.18, -2.1), (0.16, -2.1), (0.16, 0.0), (0.42, 0.3), (0.46, 1.3), (0.2, 2.1), (-0.14, 2.1), (-0.14, 0.0)]
    for pts, u in ((garfo, -3.7), (faca, 3.7)):
        desenho(m, "Casca", OURO, [(u + x, 6.3 + y) for x, y in pts], face, 0.1)
    # a chaminé da cozinha, de chapéu de cozinheiro
    with m.em((1.9, CUME - 0.5, -4.4)):
        m.cylinder("Casca", FERRO, 1.9, 0.62, pos=(0, 0.95, 0), segments=9)
        m.lathe("Casca", BRANCO, [(0.96, 1.6), (1.0, 2.5), (1.36, 2.8), (1.66, 3.3), (1.5, 3.9), (0.9, 4.25), (0.0, 4.3)], segments=11)
        for a in range(5):
            t = 2 * math.pi * a / 5
            m.sphere("Casca", BRANCO, 0.66, pos=(1.15 * math.cos(t), 3.55, 1.15 * math.sin(t)), segments=6, rings=4)
        m.lathe("Casca", TOMATE, [(1.0, 1.62), (1.04, 1.7), (1.05, 2.0), (1.0, 2.08)], segments=11)
    m.pivot()
    return m


def mesa(m, s, z, prato="cafe"):
    """A mesinha de janela com os dois bancos de couro, a toalha xadrez e o abajur aceso."""
    x = s * 3.42
    tampo = PISO + 2.75
    m.cylinder("Metal", OURO, 2.6, 0.16, pos=(x, PISO + 1.3, z), segments=6)
    m.rb("Toalha", BRANCO, (2.14, 0.26, 2.72), (x, tampo, z), r=0.12)
    x0, x1 = x - 1.07 * s, x + 1.06 * s  # a beirada do corredor
    ondas = ((0.0, 0.42), (0.2, 0.6), (0.5, 0.68), (0.8, 0.6), (1.0, 0.42))  # a barra da toalha, em xadrez, cada pano com a pontinha redonda

    def pano(cor, p, q, olha):
        ao = lambda t, y: tuple(a + (b - a) * t for a, b in zip((p[0], tampo - y, p[1]), (q[0], tampo - y, q[1])))  # noqa: E731
        m.cru("Toalha", cor, [[ao(0.0, -0.06), ao(1.0, -0.06)] + [ao(t, y) for t, y in ondas[::-1]]], olha)

    n = 5
    for k in range(n):
        a, b = z - 1.36 + 2.72 * k / n, z - 1.36 + 2.72 * (k + 1) / n
        pano(TOMATE if k % 2 == 0 else BRANCO, (x0 - 0.02 * s, a), (x0 - 0.02 * s, b), (-s, 0, 0))
    for lado in (-1, 1):
        for k in range(4):
            a, b = x0 + (x1 - x0) * k / 4, x0 + (x1 - x0) * (k + 1) / 4
            pano(BRANCO if k % 2 == 0 else TOMATE, (a, z + lado * 1.38), (b, z + lado * 1.38), (0, 0, lado))
        zb = z + lado * 2.5
        m.rb("Banco", TOMATE, (2.1, 0.56, 1.6), (x, PISO + 1.55, zb), r=0.25)
        m.box("Banco", MADEIRA_D, (1.9, 1.3, 1.1), pos=(x, PISO + 0.65, zb + 0.1 * lado))
        m.rb("Banco", TOMATE, (2.1, 2.75, 0.56), (x, PISO + 2.7, zb + 0.72 * lado), r=0.25, rot=(6 * lado, 0, 0))
    with m.em((s * 4.02, tampo + 0.12, z + 0.5)):  # o abajur: a cúpula de pano, com a luz lá dentro
        m.lathe("Metal", OURO, [(0.34, 0.0), (0.3, 0.08), (0.08, 0.16), (0.07, 0.8)], segments=7)
        m.lathe("Abajur", C(255, 214, 158), [(0.52, 0.56), (0.55, 0.62), (0.31, 1.27)], segments=11)
        m.disco("Luz", FIO, (0, 1.2, 0), 0.31, 11, **NEON)
    if prato == "cafe":
        xicara(m, "Louca", BRANCO, CAFE, (x - s * 0.4, tampo + 0.13, z - 0.5), 0.62, 90, TURQ)
    else:  # a sobremesa que ninguém terminou
        m.lathe("Louca", TURQ, [(0.3, 0.0), (0.72, 0.12), (0.0, 0.08)], pos=(x - s * 0.36, tampo + 0.13, z - 0.45), segments=11)
        m.lathe("Louca", C(196, 116, 48), [(0.47, 0.0), (0.38, 0.36), (0.29, 0.46), (0.0, 0.47)], pos=(x - s * 0.36, tampo + 0.21, z - 0.45), segments=11)
        m.sphere("Louca", TOMATE, 0.13, pos=(x - s * 0.36, tampo + 0.76, z - 0.45), segments=6, rings=4)


CACTO, CACTO_D = C(74, 158, 88), C(48, 122, 74)


def garcom(m, pos, giro, s):
    """O garçom: um cacto de gravata-borboleta, bigode e bandeja, cochilando em pé no vaso. Olha para +Z."""
    g = "Garcom"
    with m.em(pos, (0, giro, 0), (s, s, s)):
        m.lathe(g, C(206, 104, 66), [(0.62, 0.0), (0.86, 0.95), (1.02, 0.98), (1.0, 1.25), (0.8, 1.25)], segments=12)
        m.disco(g, CAFE, (0, 1.14, 0), 0.9, 10)
        # o corpo de gomos: o torno com os lados pulando para dentro e para fora
        def gomos(raio, y0, y1, n=7):
            aneis = []
            for t, k in ((0.0, 0.88), (0.3, 1.0), (0.74, 0.97), (0.9, 0.76), (1.0, 0.32)):
                aneis.append([(raio * k * (1.0 if i % 2 else 0.86) * math.cos(math.pi * i / n), y0 + (y1 - y0) * t, raio * k * (1.0 if i % 2 else 0.86) * math.sin(math.pi * i / n)) for i in range(2 * n + 1)])
            for a, b in zip(aneis, aneis[1:]):
                m.fita(g, CACTO, a, b, lambda q: (q.x, 0.2, q.z))
            m.cru(g, CACTO, [aneis[-1][:-1]], CIMA, weld=0)
        gomos(0.86, 1.1, 5.4)
        m.tube(g, CACTO, [(0.7, 2.7, 0.1), (1.35, 2.75, 0.45), (1.5, 3.1, 1.0)], [0.34, 0.34, 0.3], segments=7, cap_rings=1)  # o braço da bandeja
        m.tube(g, CACTO, [(-0.7, 3.0, 0.0), (-1.24, 2.86, 0.0), (-1.42, 3.2, 0.0), (-1.42, 3.7, 0.0)], [0.34, 0.34, 0.32, 0.28], segments=7, cap_rings=1)
        m.cylinder(g, FERRO_L, 0.1, 0.95, pos=(1.5, 3.46, 1.05), segments=13)
        xicara(m, g, BRANCO, CAFE, (1.5, 3.5, 1.05), 0.72, 40)
        # o avental, a gravata, o bigode e os olhos fechados
        m.cru(g, BRANCO, [[(-0.5, 2.7, 0.8), (0.5, 2.7, 0.8), (0.62, 1.3, 0.98), (-0.62, 1.3, 0.98)]], (0, 0.1, 1))
        for x in (-1, 1):
            m.cru(g, TOMATE, [[(0.0, 3.08, 0.98), (0.56 * x, 3.38, 0.9), (0.56 * x, 2.8, 0.9)]], (0, 0, 1))
            m.cru(g, CAFE, [[(0.0, 3.74, 0.99), (0.34 * x, 3.82, 0.98), (0.66 * x, 3.62, 0.86), (0.3 * x, 3.5, 0.98), (0.0, 3.56, 1.0)]], (0, 0, 1))
            olho_fechado(m, g, INK, 0.34 * x, 4.3, 0.86, 0.17, grosso=0.05)
        m.box(g, TOMATE, (0.2, 0.26, 0.12), pos=(0, 3.08, 0.98))
        m.lathe(g, C(255, 132, 164), [(0.12, 0.0), (0.46, 0.22), (0.2, 0.24)], pos=(0.24, 5.34, 0), segments=7)  # a flor na cabeça
        m.sphere(g, OURO, 0.17, pos=(0.24, 5.58, 0), segments=5, rings=3)


def restaurante_dentro():
    m = Peca("TremRestauranteDentro", limit=round(VAGAO_TRIS * FOLGA), view=(-0.4, 0.6, -1.0))
    miolo(m, C(214, 238, 228), C(194, 226, 216), TURQ_D, C(22, 92, 100), C(206, 152, 102), VINHO, OURO, REST_JAN, porta_rua=True)
    mesa(m, -1, -8.4)
    mesa(m, -1, 8.4, "pudim")
    mesa(m, 1, -8.4, "pudim")
    # o balcão do café, com a máquina bufando e o pão de queijo na redoma
    m.rb("Movel", TOMATE, (1.7, 3.0, 7.4), (3.66, PISO + 1.5, 0), r=0.34)
    tampo(m, "Movel", NATA, (2.1, 0.4, 7.9), (3.5, PISO + 3.07, 0))
    for k in range(3):
        almofada_x(m, "Movel", mix(TOMATE, BRANCO, 0.16), -2.35 + 2.35 * k, 3.5, 1.9, 1.9, 2.8)
    topo = PISO + 3.27
    with m.em((3.7, topo, -1.6), (0, -90, 0)):  # a máquina de café, olhando para o corredor
        m.rb("Metal", OURO, (2.3, 0.36, 1.3), (0, 0.2, 0), r=0.16)
        m.cylinder("Metal", C(226, 230, 240), 1.6, 0.72, pos=(0, 1.35, -0.1), segments=14)
        m.lathe("Metal", OURO, [(0.8, 2.04), (0.88, 2.12), (0.76, 2.38), (0.18, 2.72), (0.22, 2.94), (0.0, 3.12)], pos=(0, 0, -0.1), segments=13)
        for x in (-0.8, 0.8):
            m.sweep("Metal", OURO, [(x * 0.7, 1.4, 0.2), (x, 1.4, 0.55), (x, 0.95, 0.6)], 0.1, segments=5)
        m.cylinder("Metal", TOMATE, 0.12, 0.3, pos=(0, 1.5, 0.62), axis="Z", segments=8)
    with m.em((3.55, topo, 1.9)):
        m.lathe("Louca", BRANCO, [(0.5, 0.0), (0.22, 0.16), (0.98, 0.35), (1.0, 0.42), (0.0, 0.44)], segments=13)
        for x, y, z in ((-0.36, 0.64, -0.28), (0.34, 0.64, -0.24), (0.0, 0.64, 0.38), (0.0, 1.0, 0.0)):
            m.sphere("Louca", PAO, 0.37, pos=(x, y, z), scale=(1, 0.84, 1), segments=8, rings=4)
        m.lathe("Bulbo", VIDRO, [(0.9, 0.44), (0.9, 0.96), (0.7, 1.38), (0.0, 1.62)], segments=13, **GLASS)
        m.sphere("Metal", OURO, 0.15, pos=(0, 1.72, 0), segments=8, rings=5)
    garcom(m, (3.45, PISO, 5.9), -90, 1.0)
    # a vitrola em cima do gaveteiro
    m.rb("Movel", TURQ_D, (1.8, 2.7, 2.6), (3.6, PISO + 1.35, 10.2), r=0.26)
    almofada_x(m, "Movel", TURQ, 10.2, 3.4, 2.0, 1.9, 2.7)
    with m.em((3.6, PISO + 2.7, 10.2), (0, -90, 0)):
        m.rb("Movel", MADEIRA, (1.7, 0.6, 1.5), (0, 0.3, 0), r=0.16)
        m.cylinder("Movel", INK, 0.1, 0.66, pos=(0, 0.66, 0), segments=14)
        m.sweep("Metal", OURO, [(0.55, 0.7, -0.5), (0.55, 1.3, -0.62), (0.5, 1.7, -0.56), (0.3, 1.9, -0.1)], [0.1, 0.12, 0.14, 0.2], segments=7, caps=False)
        m.lathe("Metal", OURO, [(0.2, 0.0), (0.42, 0.62), (0.9, 1.06), (1.28, 1.2), (0.6, 0.88), (0.0, 0.4)], pos=(0.3, 1.85, -0.2), rot=(58, 0, 14), segments=12)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o vagão-dormitório
INDIGO, INDIGO_D, NOITE = C(76, 72, 164), C(54, 50, 128), C(48, 46, 104)
LILAS, LILAS_L = C(170, 160, 226), C(214, 208, 244)
LEITO_JAN = {s: [jan(z, 1.7, y0, y1, 0.75) for z in (-7.8, 7.8) for y0, y1 in ((4.0, 5.9), (7.5, 9.4))] for s in (-1, 1)}
TATU, TATU_E, TATU_R = C(176, 136, 112), C(134, 98, 84), C(236, 196, 172)  # o bicho das obras (Entradas.py)


def leito():
    m = Peca("TremLeito", limit=round(VAGAO_TRIS * FOLGA), view=(-1.25, 0.42, -0.95))
    casco(m, INDIGO, INDIGO_D, NOITE, INDIGO, LEITO_JAN, (LILAS_L, LILAS, OURO), (.66, .8, .56, .74), andar=6.6, pula=[(0, 4.6)], painel=False)
    for s in (-1, 1):  # a lua dormindo e as estrelas
        face = por_fora(s)
        to3, olha = face
        lua(m, "Casca", C(255, 226, 132), -0.3, 6.25, 2.55, face, 0.26, 12)
        cx, cy = -1.75, 6.3
        for r_, (du, dv) in ((0.4, (0.0, 0.25)),):
            arco = [to3(cx + du + r_ * math.cos(math.radians(a)), cy + dv + r_ * 0.7 * math.sin(math.radians(a)), -0.3) for a in (200, 235, 270, 305, 340)]
            m.sweep("Casca", INDIGO_D, arco, 0.08, segments=3, caps=False)
        m.sweep("Casca", INDIGO_D, [to3(cx + 0.1 + 0.34 * math.cos(math.radians(a)), cy - 0.75 + 0.3 * math.sin(math.radians(a)), -0.3) for a in (215, 270, 325)], 0.07, segments=3, caps=False)
        for u, v, r in ((1.7, 7.9, 0.62), (3.3, 5.4, 0.46), (1.6, 4.4, 0.36), (3.6, 8.6, 0.3), (-3.9, 8.9, 0.4), (-4.1, 3.9, 0.34)):
            estrela(m, "Casca", OURO, u, v, r, face, 0.08, 10 * u)
    # o varal no teto: o pijama de listra, a ceroula e um pé de meia (o outro ninguém achou)
    y0 = CUME - 0.3
    for z in (-9.0, 9.0):
        m.cylinder("Casca", MADEIRA_L, 3.7, 0.17, pos=(0, y0 + 1.85, z), segments=6)
        m.sphere("Casca", OURO, 0.3, pos=(0, y0 + 3.8, z), segments=6, rings=4)
    corda = [(0, y0 + 3.55 - 0.9 * (1 - (z / 9.0) ** 2), z) for z in (-9.0, -6.0, -3.0, 0.0, 3.0, 6.0, 9.0)]
    m.sweep("Casca", CREME, corda, 0.07, segments=3, caps=False)
    fio = lambda z: y0 + 3.55 - 0.9 * (1 - (z / 9.0) ** 2)  # noqa: E731

    def roupa(cor, pts, z, listra=None):
        y = fio(z)
        for lado in (-1, 1):
            m.cru("Casca", cor, [[(lado * 0.09, y + b, z + a) for a, b in pts]], (lado, 0, 0), weld=0)
            for b0, b1, a0, a1 in listra or ():
                m.cru("Casca", BRANCO, [[(lado * 0.13, y + b0, z + a0), (lado * 0.13, y + b0, z + a1), (lado * 0.13, y + b1, z + a1), (lado * 0.13, y + b1, z + a0)]], (lado, 0, 0), weld=0)

    roupa(TOMATE, [(-0.8, 0.12), (0.8, 0.12), (1.7, -0.7), (1.25, -1.15), (0.85, -0.8), (0.9, -2.3), (-0.9, -2.3), (-0.85, -0.8), (-1.25, -1.15), (-1.7, -0.7)], -4.6,
          [(-0.62, -0.36, -0.86, 0.86), (-1.22, -0.96, -0.86, 0.86), (-1.82, -1.56, -0.88, 0.88)])
    roupa(TOMATE, [(-0.85, 0.12), (0.85, 0.12), (1.0, -2.4), (0.2, -2.4), (0.0, -0.9), (-0.2, -2.4), (-1.0, -2.4)], -0.6, [(-0.5, -0.24, -0.86, 0.86)])
    roupa(C(120, 200, 214), [(-0.4, 0.12), (0.4, 0.12), (0.4, -1.2), (1.05, -1.5), (0.95, -1.95), (-0.2, -1.95), (-0.42, -1.6)], 3.0, [(-0.4, -0.16, -0.4, 0.4), (-0.86, -0.62, -0.4, 0.4)])
    m.pivot()
    return m


def dorminhoco(m, x, y, z, vira, cor, s=1.0):
    """O tatu mascarado roncando: a cabeça no travesseiro, de focinho para cima, e a barriga embaixo da coberta, que segue para vira * Z."""
    g = "Tatu"
    with m.em((x, y, z), (0, 0 if vira > 0 else 180, 0), (s, s, s)):
        m.sphere(g, cor, 1.0, pos=(0, 0.16, 2.5), scale=(0.98, 0.9, 1.9), segments=8, rings=5)
        with m.em((0, 0.62, 0.0), (-58, 0, 0)):  # o rosto para cima
            m.sphere(g, TATU_R, 0.74, segments=9, rings=5)
            m.sphere(g, TATU, 0.76, pos=(0, 0.36, -0.12), scale=(1.0, 0.72, 0.94), segments=8, rings=4)
            m.sphere(g, INK, 0.76, pos=(0, 0.14, 0.05), scale=(1.03, 0.42, 1.0), segments=9, rings=4)
            m.tube(g, TATU_R, [(0, -0.12, 0.5), (0, -0.3, 1.1), (0, -0.34, 1.5)], [0.42, 0.28, 0.2], segments=6, cap_rings=1)
            m.sphere(g, TATU_E, 0.2, pos=(0, -0.32, 1.6), segments=6, rings=3)
            for x_ in (-0.33, 0.33):
                m.cru(g, TATU_R, [[(x_ + 0.21 * math.cos(math.pi * k / 4), 0.14 + 0.17 * math.sin(math.pi * k / 4), 0.8) for k in range(8)]], (0, 0, 1), weld=0)
                olho_fechado(m, g, INK, x_, 0.16, 0.83, 0.16, grosso=0.045)
            for x_ in (-1, 1):
                m.sphere(g, TATU_E, 0.46, pos=(0.62 * x_, 0.7, -0.2), rot=(0, 0, -28 * x_), scale=(0.42, 1.0, 0.3), segments=6, rings=3)


def travesseiro(m, x, y, z, w=1.7, h=0.5, d=1.5):
    """O travesseiro fofo: a barriga e as quatro beiradas caídas (só o que se vê de cima)."""
    fora = lp.rounded_outline([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], 0.3, 1)
    a = [(x + p, y, z + q) for p, q in fora]
    b = [(x + p * 0.74, y + h, z + q * 0.72) for p, q in fora]
    m.fita("Cama", LILAS_L, a + a[:1], b + b[:1], lambda c: (c.x - x, 0.8, c.z - z))
    m.cru("Cama", LILAS_L, [b], CIMA)


def beliche(m, s, z0, cores, tatus, escada=False):
    """O beliche de dois andares encostado na parede do lado s, com a cabeceira na ponta de fora do vagão."""
    x, comp, lado = s * 3.46, 7.4, 1 if z0 > 0 else -1  # a cabeceira fica em z0 + lado * comp / 2
    for z in (z0 - comp / 2, z0 + comp / 2):
        for xq in (s * 2.42,):
            m.cylinder("Beliche", MADEIRA_L, 7.9, 0.2, pos=(xq, PISO + 3.95, z), segments=6)
            m.sphere("Beliche", OURO, 0.31, pos=(xq, PISO + 8.1, z), segments=6, rings=3)
    for k, base in enumerate((PISO + 0.95, PISO + 4.55)):
        m.barra("Beliche", MADEIRA_L, (0.34, 0.84, comp), pos=(s * 2.42, base + 0.1, z0), r=0.13)
        m.cru("Beliche", MADEIRA, [[(s * 2.27, base - 0.1, z0 - comp / 2 + 0.6), (s * 2.27, base - 0.1, z0 + comp / 2 - 0.6), (s * 2.27, base + 0.3, z0 + comp / 2 - 0.6), (s * 2.27, base + 0.3, z0 - comp / 2 + 0.6)]], (-s, 0, 0))
        m.barra("Cama", BRANCO, (1.95, 0.62, comp - 0.3), pos=(x + s * 0.02, base + 0.2, z0), r=0.16)
        cab = z0 + lado * (comp / 2 - 1.0)
        travesseiro(m, x + s * 0.04, base + 0.5, cab)
        cor = cores[k]
        if tatus[k]:
            dorminhoco(m, x, base + 0.55, cab - lado * 0.1, -lado, cor, 0.92)
        else:  # a cama desarrumada
            m.barra("Cama", cor, (2.02, 0.5, 3.6), pos=(x, base + 0.42, z0 - lado * 1.5), r=0.18)
            m.barra("Cama", BRANCO, (2.08, 0.56, 0.7), pos=(x, base + 0.44, z0 + lado * 0.5), r=0.2, axis="X")
        if tatus[k]:
            m.barra("Cama", cor, (2.0, 0.4, 2.4), pos=(x, base + 0.42, z0 - lado * 2.3), r=0.14)
    if escada:
        ze = z0 - lado * (comp / 2 - 1.5)
        for dz in (-0.55, 0.55):
            m.box("Beliche", MADEIRA, (0.2, 5.6, 0.2), pos=(s * 2.24, PISO + 2.8, ze + dz))
        for k in range(5):
            m.box("Beliche", MADEIRA, (0.16, 0.18, 1.0), pos=(s * 2.24, PISO + 0.8 + 1.05 * k, ze))


def leito_dentro():
    m = Peca("TremLeitoDentro", limit=round(VAGAO_TRIS * FOLGA), view=(-0.4, 0.6, -1.0))
    miolo(m, LILAS_L, C(200, 192, 238), INDIGO, INDIGO_D, C(186, 134, 96), NOITE, OURO, LEITO_JAN, andar=6.6, lambri=3.8, forro=NOITE, luzes=())
    # o céu no forro: umas estrelas e a lua acesa
    for z in (-10.5, -3.2, 4.6, 11.0):
        for x, r in ((-1.9, 0.3), (1.4, 0.22)):
            y = CUME - 0.58 - 0.1 * x * x
            m.cru("Luz", LUZ, [[(x + (r if k % 2 == 0 else r / 2) * math.sin(math.pi * k / 5), y, z + x * 0.6 + (r if k % 2 == 0 else r / 2) * math.cos(math.pi * k / 5)) for k in range(10)]], BAIXO, weld=0, **NEON)
    for z in (-7.4, 7.4):
        with m.em((0, 11.0, z)):
            m.cylinder("Lustre", OURO, 1.3, 0.07, pos=(0, 1.2, 0), segments=4)
            for lado in (-1, 1):
                face = (lambda u, v, w, l=lado: (l * u, v, l * (0.1 - w))), (0, 0, lado)
                fora = [(0.75 * math.cos(math.radians(a)), 0.75 * math.sin(math.radians(a))) for a in range(55, 306, 25)]
                dentro = [(0.39 + 0.6 * math.cos(math.radians(a)), 0.6 * math.sin(math.radians(a))) for a in [285 - 21 * k for k in range(11)]]
                to3, olha = face
                m.fita("Luz", LUZ, [to3(u * lado, v, 0) for u, v in fora], [to3(u * lado, v, 0) for u, v in dentro[::-1]], olha, **NEON)
    beliche(m, -1, -8.6, (TOMATE, TURQ), (True, False), True)
    beliche(m, 1, -8.6, (OURO, C(120, 200, 140)), (False, True))
    beliche(m, -1, 8.6, (C(120, 200, 140), OURO), (False, False))
    beliche(m, 1, 8.6, (TURQ, TOMATE), (True, False), True)
    # o criado-mudo com o despertador de algodão no ouvido
    m.rb("Movel", INDIGO, (1.8, 2.7, 2.4), (3.55, PISO + 1.35, 0.6), r=0.28)
    for y in (PISO + 0.85, PISO + 1.95):
        almofada_x(m, "Movel", LILAS, 0.6, y, 1.9, 0.9, 2.64)
        m.sphere("Lustre", OURO, 0.15, pos=(2.5, y, 0.6), segments=5, rings=3)
    with m.em((3.4, PISO + 2.7, 0.6), (0, -90, 0)):
        m.cylinder("Relogio", TOMATE, 0.8, 0.98, pos=(0, 1.2, 0), axis="Z", segments=14)
        m.cylinder("Relogio", BRANCO, 0.1, 0.8, pos=(0, 1.2, 0.42), axis="Z", segments=14)
        for rot, comp in ((-52, 0.5), (118, 0.62)):
            m.box("Relogio", INK, (0.1, comp, 0.06), pos=(0.5 * comp * math.sin(math.radians(-rot)) * 1.0, 1.2 + 0.5 * comp * math.cos(math.radians(rot)), 0.5), rot=(0, 0, rot))
        for x in (-1, 1):
            m.box("Relogio", OURO, (0.18, 0.5, 0.2), pos=(0.62 * x, 0.24, 0), rot=(0, 0, 24 * x))
            m.sphere("Relogio", OURO, 0.42, pos=(0.62 * x, 2.2, 0), scale=(1, 0.8, 1), segments=8, rings=4)
            m.sphere("Relogio", BRANCO, 0.34, pos=(0.98 * x, 2.02, 0.12), segments=6, rings=4)
    for z, giro in ((-0.9, 12), (-0.1, -8)):  # as pantufas
        with m.em((2.75, PISO + 0.06, z - 1.2), (0, -90 + giro, 0)):
            m.sphere("Pantufa", C(255, 150, 170), 0.42, pos=(0, 0.2, 0.2), scale=(0.72, 0.62, 1.3), segments=7, rings=4)
    # as malas de quem perdeu a estação
    for w, h, d, y, giro, cor in ((1.7, 1.1, 3.0, 0.55, 4, VINHO), (1.6, 0.9, 2.5, 1.55, -6, VERDE), (1.4, 0.8, 1.8, 2.4, 9, OURO)):
        with m.em((-3.45, PISO + y, 0), (0, giro, 0)):
            m.rb("Mala", cor, (w, h, d), r=0.24)
            for z in (-d * 0.3, d * 0.3):
                m.box("Mala", MADEIRA_D, (w + 0.06, h + 0.06, 0.2), pos=(0, 0, z))
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o vagão de carga
FENO, FENO_D = C(244, 204, 104), C(206, 156, 66)


def caixote(m, pos, tam, giro=0.0, cor=MADEIRA_L, borda=MADEIRA, seta=False):
    """O caixote de ripas: em cada face, a moldura saltada e a travessa em diagonal."""
    w, h, d = tam
    with m.em((pos[0], pos[1] + h / 2, pos[2]), (0, giro, 0)):
        m.box("Caixote", cor, (w, h, d))
        faces = [((lambda u, v, q: (u, v, d / 2 - q)), (0, 0, 1), w), ((lambda u, v, q: (-u, v, -d / 2 + q)), (0, 0, -1), w),
                 ((lambda u, v, q: (w / 2 - q, v, -u)), (1, 0, 0), d), ((lambda u, v, q: (-w / 2 + q, v, u)), (-1, 0, 0), d)]
        for f3, olha, larg in faces:
            a, b = larg / 2 + 0.05, h / 2 + 0.05
            pts = [(-a + 0.36, -b + 0.36), (a - 0.36, -b + 0.36), (a - 0.36, b - 0.36), (-a + 0.36, b - 0.36)]
            fora = [(-a, -b), (a, -b), (a, b), (-a, b)]
            m.cru("Caixote", borda, [[f3(*fora[i], -0.1), f3(*fora[(i + 1) % 4], -0.1), f3(*pts[(i + 1) % 4], -0.1), f3(*pts[i], -0.1)] for i in range(4)], olha)
            if seta:  # a seta de "este lado para cima", de cabeça para baixo
                desenho(m, "Caixote", VINHO, [(-0.16, 0.6), (0.16, 0.6), (0.16, 0.0), (0.46, 0.0), (0.0, -0.62), (-0.46, 0.0), (-0.16, 0.0)], (f3, olha), 0.04)
            else:
                m.cru("Caixote", borda, [[f3(-a + 0.36, -b + 0.36, -0.08), f3(-a + 0.76, -b + 0.36, -0.08), f3(a - 0.36, b - 0.36, -0.08), f3(a - 0.76, b - 0.36, -0.08)]], olha, weld=0)
        t = 0.05
        m.cru("Caixote", borda, [[(-w / 2 - t, h / 2 + 0.1, -d / 2 - t), (w / 2 + t, h / 2 + 0.1, -d / 2 - t), (w / 2 - 0.3, h / 2 + 0.1, -d / 2 + 0.3), (-w / 2 + 0.3, h / 2 + 0.1, -d / 2 + 0.3)],
                                 [(-w / 2 - t, h / 2 + 0.1, d / 2 + t), (w / 2 + t, h / 2 + 0.1, d / 2 + t), (w / 2 - 0.3, h / 2 + 0.1, d / 2 - 0.3), (-w / 2 + 0.3, h / 2 + 0.1, d / 2 - 0.3)],
                                 [(-w / 2 - t, h / 2 + 0.1, -d / 2 - t), (-w / 2 - t, h / 2 + 0.1, d / 2 + t), (-w / 2 + 0.3, h / 2 + 0.1, d / 2 - 0.3), (-w / 2 + 0.3, h / 2 + 0.1, -d / 2 + 0.3)],
                                 [(w / 2 + t, h / 2 + 0.1, -d / 2 - t), (w / 2 + t, h / 2 + 0.1, d / 2 + t), (w / 2 - 0.3, h / 2 + 0.1, d / 2 - 0.3), (w / 2 - 0.3, h / 2 + 0.1, -d / 2 + 0.3)]], CIMA)


def fardo(m, pos, giro=0.0, tam=(2.0, 1.7, 3.0), tomba=0.0):
    w, h, d = tam
    with m.em((pos[0], pos[1] + h / 2, pos[2]), (tomba, giro, 0)):
        m.barra("Feno", FENO, tam, r=0.34)
        for z in (-d * 0.24, d * 0.24):
            m.box("Feno", VINHO, (w + 0.05, h + 0.05, 0.14), pos=(0, 0, z))
        rnd = random.Random(int(pos[2] * 7))
        for k in range(9):  # os fiapos
            x, y, z = rnd.uniform(-w / 2, w / 2), rnd.uniform(-h / 2, h / 2), rnd.choice((-1, 1)) * d / 2
            m.cru("Feno", FENO_D, [[(x - 0.06, y, z), (x + 0.06, y, z), (x + rnd.uniform(-0.4, 0.4), y + rnd.uniform(-0.3, 0.4), z * 1.18)]], (0, 0.4, z))


def carga():
    m = Peca("TremCarga", limit=round(VAGAO_TRIS * FOLGA), view=(-1.0, 0.8, -1.0))
    chassi(m, VAGAO)
    meio = VAGAO / 2
    m.box("Piso", MADEIRA, (2 * FORA, 0.3, VAGAO), pos=(0, PISO - 0.15, 0))
    for k in range(1, 15):
        z = -meio + VAGAO * k / 15
        m.cru("Piso", MADEIRA_D, [[(-FORA + 0.2, PISO + 0.03, z - 0.06), (FORA - 0.2, PISO + 0.03, z - 0.06), (FORA - 0.2, PISO + 0.03, z + 0.06), (-FORA + 0.2, PISO + 0.03, z + 0.06)]], CIMA)
    for s in (-1, 1):  # as laterais de ripa e os montantes, com a ponta de ferro
        for k in range(3):
            m.barra("Ripa", MADEIRA_L if k % 2 else mix(MADEIRA_L, MADEIRA, 0.45), (0.3, 0.98, VAGAO - 0.1), pos=(s * (FORA - 0.3), PISO + 0.62 + 1.12 * k, 0), r=0.1)
        for k in range(5):
            z = -meio + 0.35 + (VAGAO - 0.7) * k / 4
            m.barra("Ripa", MADEIRA, (0.42, 4.3, 0.6), pos=(s * (FORA - 0.02), PISO + 1.75, z), r=0.12, axis="Y")
        for z in (-meio + 0.25, meio - 0.25):
            for k in range(3):
                m.box("Ripa", MADEIRA_L if k % 2 else mix(MADEIRA_L, MADEIRA, 0.45), (2.1, 0.98, 0.3), pos=(s * 3.7, PISO + 0.62 + 1.12 * k, z))
            m.barra("Ripa", MADEIRA, (0.5, 4.6, 0.5), pos=(s * 2.72, PISO + 2.0, z), r=0.14, axis="Y")
            m.sphere("Ferro", OURO, 0.36, pos=(s * 2.72, PISO + 4.5, z), segments=7, rings=4)
    y = PISO
    caixote(m, (3.35, y, -10.6), (2.0, 2.0, 3.0), 0)
    caixote(m, (3.4, y + 2.1, -11.0), (1.8, 1.7, 1.9), 8, seta=True)
    caixote(m, (-3.35, y, -6.8), (2.0, 2.6, 2.8), 0, C(120, 176, 170), C(70, 126, 124))
    caixote(m, (3.35, y, 4.0), (2.0, 2.7, 2.7), 0, MADEIRA_L, MADEIRA)
    caixote(m, (-3.4, y, 11.2), (1.9, 1.8, 2.2), -6, seta=True)
    # o caixote de olhos: alguém pegou carona
    m.cru("Caixote", MADEIRA_D, [[(2.3, y + 1.2, 3.1), (2.3, y + 1.2, 4.9), (2.3, y + 1.95, 4.9), (2.3, y + 1.95, 3.1)]], (-1, 0, 0))
    olhinhos_x(m, 2.24, y + 1.58, 4.0, 0.27)
    fardo(m, (3.4, y, -5.6))
    fardo(m, (3.45, y + 1.72, -5.3), 7, (1.8, 1.5, 2.6))
    fardo(m, (-3.4, y, 0.4))
    fardo(m, (-3.4, y, 3.7), 0, (2.0, 1.6, 2.8))
    fardo(m, (3.4, y, 9.4), -4)
    # a tampa de trás caiu faz tempo: virou rampa
    ramp = MEDIDAS["rampa"]
    giro = math.degrees(math.atan2(PISO, ramp))
    with m.em((0, PISO / 2, meio + ramp / 2), (giro, 0, 0)):
        comp = math.hypot(PISO, ramp) + 0.3
        for k in range(5):
            m.barra("Ripa", MADEIRA_L if k % 2 else mix(MADEIRA_L, MADEIRA, 0.45), (1.02, 0.26, comp), pos=(-2.08 + 1.04 * k, -0.13, 0), r=0.08)
        for z in (-1.7, 0.0, 1.7):
            m.box("Ripa", MADEIRA, (5.3, 0.14, 0.4), pos=(0, 0.05, z))
    # o barril com o cacto que ninguém regou
    with m.em((-3.45, y, -11.4)):
        m.lathe("Barril", MADEIRA, [(0.78, 0.0), (1.0, 0.7), (1.02, 1.3), (0.82, 2.1), (0.7, 2.1), (0.7, 1.9), (0.0, 1.9)], segments=11)
        for yy, r in ((0.45, 0.93), (1.65, 0.96)):
            cinta(m, "Ferro", FERRO, r, 0.26, 0.08, pos=(0, yy, 0), axis="Y", seg=11)
        m.sphere("Cacto", CACTO, 0.62, pos=(0, 2.3, 0), scale=(1, 1.1, 1), segments=9, rings=6)
        m.sphere("Cacto", CACTO, 0.36, pos=(0.5, 2.9, 0.1), segments=7, rings=4)
        m.sphere("Cacto", C(255, 132, 164), 0.18, pos=(0.0, 3.02, 0), segments=5, rings=3)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- as peças pequenas
def passagem():
    """O que liga um vagão no outro: a chapa do piso, os gradis dos dois lados e o engate embaixo. Pivot no meio do vão, na areia."""
    m = Peca("TremPassagem", limit=900, view=(-1.0, 0.7, -1.0))
    vz = MEDIDAS["vao"] + 0.1
    m.barra("Chapa", FERRO_L, (5.7, 0.36, vz), pos=(0, PISO - 0.2, 0), r=0.12)
    for z in (-0.8, 0.0, 0.8):
        m.cru("Chapa", FERRO, [[(-2.4, PISO + 0.02, z - 0.08), (2.4, PISO + 0.02, z - 0.08), (2.4, PISO + 0.02, z + 0.08), (-2.4, PISO + 0.02, z + 0.08)]], CIMA)
    for s in (-1, 1):
        x = s * 2.82
        for z in (-1.0, 1.0):
            m.cylinder("Gradil", FERRO, 3.3, 0.15, pos=(x, PISO + 1.6, z), segments=6)
            m.sphere("Bola", OURO, 0.27, pos=(x, PISO + 3.4, z), segments=7, rings=4)
        for y in (0.9, 2.9):
            m.sweep("Gradil", FERRO, [(x, PISO + y, -1.0), (x, PISO + y, 1.0)], 0.11, segments=4, caps=False)
        for a, b in ((0.9, 2.9), (2.9, 0.9)):  # o xis do meio
            m.sweep("Gradil", FERRO_L, [(x, PISO + a, -1.0), (x, PISO + b, 1.0)], 0.09, segments=4, caps=False)
    m.barra("Engate", FERRO, (0.9, 0.8, vz + 0.6), pos=(0, 0.95, 0), r=0.24)
    m.cylinder("Engate", OURO, 1.2, 0.3, pos=(0, 1.1, 0), segments=7)
    m.pivot()
    return m


def porta():
    """A porta de correr entre os vagões, aberta: as duas folhas moram dentro da parede da ponta. Pivot no chão do vão; a tela corre cada
    folha (PortaE_, PortaD_) para o meio na hora da portada."""
    m = Peca("TremPorta", limit=700, view=(-0.4, 0.3, -1.0))
    m.separate("PortaE")
    m.separate("PortaD")
    w, h = PORTA_W / 2, PORTA_H
    for rot, s in (("PortaE", -1), ("PortaD", 1)):
        x = s * (w + w / 2 + 0.02)
        m.barra(rot, VINHO, (w - 0.02, h, 0.24), pos=(x, h / 2, 0), r=0.08, axis="Y")
        for lado in (-1, 1):
            face = (lambda u, v, q, l=lado: (l * u, v, l * (0.12 - q))), (0, 0, lado)
            u = lado * x
            almofada(m, rot, VINHO_D, u - 0.86, u + 0.86, 0.5, 3.2, face, 0.06, 0.12)
            pts = vao(u, 0.72, 4.2, 6.9, 0.6, 4)
            moldura(m, rot, OURO, pts, face, 0.24, 0.07, tiras=1)
            m.cru(rot, C(255, 226, 150), [[face[0](a, b, -0.02) for a, b in pts]], face[1])
            letra_z(m, rot, VINHO_D, u, 5.5, 0.9, face, 0.06)  # "não perturbe", sem precisar de palavra
            m.cru(rot, OURO, [[face[0](a, b, -0.09) for a, b in ((-lado * 0 + u - s * lado * 0.98, 3.4), (u - s * lado * 0.78, 3.4), (u - s * lado * 0.78, 4.9), (u - s * lado * 0.98, 4.9))]], face[1], weld=0)
    m.pivot()
    return m


def trilho():
    """Um pedaço de 20 studs de trilho, para repetir. O meio some embaixo do trem: o que se vê é a ponta dos dormentes."""
    m = Peca("TremTrilho", limit=TRILHO_TRIS, view=(-1.0, 0.8, -1.0))
    rnd = random.Random(3)
    for s in (-1, 1):
        m.barra("Trilho", FERRO_L, (0.5, 0.34, 20.0), pos=(s * 4.1, 0.42, 0), r=0.1)
        m.box("Trilho", FERRO, (0.86, 0.16, 20.0), pos=(s * 4.1, 0.2, 0))
    for k in range(8):
        z = -8.75 + 2.5 * k
        g = rnd.uniform(-4, 4)
        m.barra("Dormente", MADEIRA_D if k % 3 else mix(MADEIRA_D, MADEIRA, 0.5), (12.6, 0.5, 1.15), pos=(rnd.uniform(-0.25, 0.25), 0.0, z), r=0.12, rot=(0, g, 0), axis="X")
        for s in (-1, 1):
            m.box("Trilho", FERRO, (0.24, 0.2, 0.24), pos=(s * 4.72, 0.3, z))
    m.pivot()
    return m


def duna():
    """A areia que o vento encostou no trem: baixa e comprida, some no chão do lado da rua (-X) e sobe devagar até a roda (a crista, em x = 0);
    atrás dela cai de uma vez, já debaixo do trem. As ondinhas são do vento. Repete em tamanhos e giros diferentes."""
    m = Peca("TremDuna", limit=400, view=(-1.0, 0.6, -0.6))
    nu, comp, fora, tras, alt = 16, 14.0, 5.2, 1.3, 1.5
    corte = (0.0, 0.2, 0.42, 0.64, 0.84, 1.0)  # do chão até a crista

    def monte(u):  # a altura e a largura ao longo do trem: o vento puxou o monte para um lado
        w = u + 0.22 * (1 - u * u)
        return max(0.0, math.cos(math.pi / 2 * w)) ** 1.5 * (1 + 0.1 * math.sin(5.0 * u + 0.6))

    def ponto(u, t, sobe=0.0):
        k = monte(u)
        x = -fora * (1 - t) * (0.1 + 0.9 * min(1.0, k) ** 0.55) + 0.22 * math.sin(3.2 * u + 1.0) * (1 - t)
        return (x, alt * k * t ** 1.7 - 0.16 * (1 - t) ** 2 + sobe, u * comp / 2)

    passo = [2 * i / nu - 1 for i in range(nu + 1)]
    linhas = [[ponto(u, t) for t in corte] + [(tras * (0.2 + 0.8 * monte(u) ** 0.5), -0.3, u * comp / 2)] for u in passo]
    for a, b in zip(linhas, linhas[1:]):
        m.fita("Areia", AREIA, a, b, CIMA)
    # as ondinhas: três riscos mais escuros acompanhando a subida
    for t, u0, u1 in ((0.36, -0.42, 0.3), (0.55, -0.56, 0.44), (0.74, -0.46, 0.2)):
        n = 9
        us = [u0 + (u1 - u0) * k / n for k in range(n + 1)]
        larg = [0.035 * math.sin(math.pi * k / n) ** 0.6 + 0.004 for k in range(n + 1)]
        ond = [t + 0.03 * math.sin(9 * u) for u in us]
        m.fita("Onda", mix(AREIA, C(150, 74, 40), 0.3), [ponto(u, q - g, 0.05) for u, q, g in zip(us, ond, larg)], [ponto(u, q + g, 0.05) for u, q, g in zip(us, ond, larg)], CIMA)
    m.pivot()
    return m


def ronco():
    """O Z de vapor que sai da chaminé. Pivot no meio dele; a tela faz subir, balançar e sumir."""
    m = Peca("TremZ", limit=200, view=(-0.4, 0.3, 1.0))
    for lado in (-1, 1):
        letra_z(m, "Vapor", BRANCO, 0, 0, 2.4, ((lambda u, v, w, l=lado: (l * u, v, -l * w)), (0, 0, lado)), 0.28)
    m.pivot()
    return m


def condutor():
    """O condutor: um tatu mascarado de quepe, sentado no degrau da cabine, dormindo com o relógio na mão. Senta em y = 0, com os pés para
    baixo, e olha para -Z. A cabeça (Cabeca_) cochila e o resto (Corpo_) pula junto quando o trem acorda."""
    m = Peca("TremTatu", limit=round(TATU_TRIS * FOLGA), view=(-0.7, 0.45, -1.3))
    azul, azul_d = C(52, 78, 150), C(38, 56, 112)
    m.separate("Corpo")
    m.separate("Cabeca")
    b, k = "Corpo", "Cabeca"
    with m.em((0, 0, 0), (0, 180, 0)):  # daqui para baixo, a frente é +Z
        for i, (r, cor, z) in enumerate(((1.72, TATU, -0.95), (1.62, TATU_E, -0.62), (1.5, TATU, -0.3))):  # o casco, atrás
            m.sphere(b, cor, 1.0, pos=(0, 1.6, z), scale=(r, r * 1.02, 0.62), segments=13, rings=6)
        m.sphere(b, azul, 1.0, pos=(0, 1.36, 0.1), scale=(1.36, 1.42, 1.16), segments=12, rings=7)  # o paletó
        m.sphere(b, CREME, 1.0, pos=(0, 1.62, 0.34), scale=(0.62, 1.05, 1.0), segments=9, rings=6)  # a camisa
        for s in (-1, 1):
            m.cru(b, azul_d, [[(0.06 * s, 0.95, 1.3), (0.62 * s, 2.35, 0.98), (0.98 * s, 2.05, 0.86), (0.72 * s, 1.3, 1.16)]], (0.3 * s, 0.1, 1))  # a lapela
            m.sphere(b, OURO, 0.13, pos=(0.42 * s, 0.86, 1.2), segments=6, rings=4)
            # a perna dobrada no degrau, a calça e a botina
            m.tube(b, azul_d, [(0.62 * s, 0.42, 0.4), (0.84 * s, 0.5, 1.5), (0.88 * s, 0.1, 1.95), (0.9 * s, -0.7, 2.0)], [0.52, 0.46, 0.44, 0.4], segments=8, cap_rings=1)
            m.sphere(b, MADEIRA_D, 0.5, pos=(0.92 * s, -1.0, 2.28), rot=(0, 12 * s, 0), scale=(0.9, 0.66, 1.4), segments=9, rings=5)
        m.cru(b, TOMATE, [[(-0.42, 2.52, 1.06), (0.0, 2.36, 1.26), (-0.42, 2.12, 1.16)], [(0.42, 2.52, 1.06), (0.0, 2.36, 1.26), (0.42, 2.12, 1.16)]], (0, 0, 1))  # a borboleta
        # um braço na barriga; o outro larga o relógio pendurado
        m.tube(b, azul, [(-1.16, 2.1, 0.1), (-1.6, 1.3, 0.6), (-0.7, 0.98, 1.3)], [0.44, 0.42, 0.36], segments=8, cap_rings=1)
        m.sphere(b, TATU_R, 0.38, pos=(-0.42, 1.0, 1.42), scale=(1.15, 0.85, 0.8), segments=8, rings=5)
        m.tube(b, azul, [(1.16, 2.1, 0.1), (1.78, 1.2, 0.5), (1.92, 0.62, 1.2)], [0.44, 0.42, 0.36], segments=8, cap_rings=1)
        m.sphere(b, TATU_R, 0.38, pos=(1.95, 0.52, 1.5), scale=(0.9, 0.85, 1.1), segments=8, rings=5)
        m.sweep(b, OURO, [(1.95, 0.4, 1.66), (1.9, 0.0, 1.8), (1.98, -0.45, 1.82)], 0.06, segments=4, caps=False)
        with m.em((1.98, -0.78, 1.86), (0, 18, 0)):
            m.cylinder(b, OURO, 0.2, 0.42, axis="Z", segments=11)
            m.cylinder(b, BRANCO, 0.24, 0.31, axis="Z", segments=10)
            m.box(b, INK, (0.05, 0.22, 0.28), pos=(0, 0.08, 0))
            m.box(b, INK, (0.18, 0.05, 0.28), pos=(0.07, 0, 0))
        # a cabeça caída para o lado: pele, testa de casco, focinho comprido, máscara, olho fechado
        with m.em((-0.12, 3.35, 0.35), (16, 8, 9)):
            m.sphere(k, TATU_R, 1.18, segments=12, rings=7)
            m.sphere(k, TATU, 1.2, pos=(0, 0.6, -0.2), scale=(0.99, 0.72, 0.92), segments=12, rings=6)
            m.sphere(k, INK, 1.21, pos=(0, 0.16, 0.06), scale=(1.03, 0.5, 1.02), segments=12, rings=5)
            m.tube(k, TATU_R, [(0, -0.2, 0.7), (0, -0.52, 1.55), (0, -0.62, 2.25)], [0.72, 0.48, 0.32], segments=9, cap_rings=1)
            m.sphere(k, TATU_E, 0.34, pos=(0, -0.58, 2.48), scale=(1.1, 0.9, 0.8), segments=8, rings=5)
            m.sweep(k, INK, [(-0.36, -0.72, 1.62), (0.0, -0.95, 1.8), (0.36, -0.72, 1.62)], 0.06, segments=3, caps=False)
            for x in (-0.52, 0.52):
                m.sphere(k, TATU_R, 0.42, pos=(x, 0.18, 1.0), scale=(1, 0.96, 0.5), segments=9, rings=5)
                olho_fechado(m, k, INK, x, 0.2, 1.24, 0.31, grosso=0.07)
            for s in (-1, 1):
                m.sphere(k, TATU_E, 0.86, pos=(1.12 * s, 1.0, -0.4), rot=(0, 0, -34 * s), scale=(0.42, 1.0, 0.3), segments=8, rings=5)
                m.sphere(k, TATU_R, 0.6, pos=(1.15 * s, 1.0, -0.2), rot=(0, 0, -34 * s), scale=(0.36, 1.0, 0.24), segments=7, rings=4)
            for a_, c in ((24, 1.0), (-16, 0.84)):  # as pontas do nó da máscara
                with m.em((-1.18, 0.2, -0.1), (0, 0, a_)):
                    for lado in (-1, 1):
                        m.cru(k, INK, [[(0, -0.12, 0.08 * lado), (-0.7 * c, -0.32, 0.08 * lado), (-1.2 * c, -0.3, 0.08 * lado), (-0.94 * c, 0.02, 0.08 * lado), (-1.18 * c, 0.3, 0.08 * lado), (-0.6 * c, 0.24, 0.08 * lado), (0, 0.12, 0.08 * lado)]], (0, 0, lado), weld=0)
            with m.em((0.08, 0.98, 0.02), (-14, 0, -8)):  # o quepe caindo na testa
                m.lathe(k, azul, [(0.98, 0.0), (0.98, 0.34), (1.32, 0.78), (1.2, 1.0), (0.0, 1.1)], segments=13)
                m.lathe(k, OURO, [(0.99, 0.04), (1.03, 0.08), (1.04, 0.28), (0.99, 0.32)], segments=13)
                m.sphere(k, INK, 0.92, pos=(0, 0.02, 0.62), rot=(20, 0, 0), scale=(0.98, 0.1, 0.86), segments=10, rings=4)
                m.box(k, OURO, (0.44, 0.44, 0.14), pos=(0, 0.6, 1.16), rot=(-28, 0, 45), bevel=0.05)
            m.sphere("Bolha", C(206, 238, 255), 0.42, pos=(0.36, -0.86, 2.76), segments=9, rings=5, **GLASS)
    m.pivot()
    return m


MODELS = [loco, palpebra, touca, correio, correio_dentro, restaurante, restaurante_dentro, leito, leito_dentro, carga, passagem, porta, trilho, duna, ronco, condutor]


def build():
    return [f() for f in MODELS]


if __name__ == "__main__":
    lp.run(build)
