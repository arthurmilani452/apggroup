"""O Natal na avenida (plano docs/superpowers/plans/2026-12-23-avenida-natal.md, frente A): seis modelos redondos e gordinhos, cada um com a
peça Pivot na origem, no chão, e a frente para -Z:
  ArvoreNatal   no lugar do chafariz da praça (no frame do pé dele): a base redonda de pedra com neve em cima (diâmetro 22, topo liso em
                y = 1, a colisão do chafariz continua por baixo), o tronco (até 3 de largura), seis saias de galhos gordos de 6,6 a 33 com
                neve pousada nas pontas, festão, bolas, laços, a estrela até y = 38 e os presentes em volta do tronco, com o lado de +Z livre
                (é ali que fica o Ladrão Noel)
  VaralNatal    o fio com barriga do alto da árvore até um poste da praça, ao longo de +X, com 14 lâmpadas
  BengalaDoce   a bengala de açúcar de listras em espiral, com o laço verde e o pé no montinho de neve
  BonecoNeve    o boneco de neve ladrão: a máscara, o nariz de cenoura, o cachecol listrado e o saquinho com o $
  LadraoNoel    o mascote do jogo (a EstatuaMascote do Praca.py) vestido de Papai Noel: a máscara de ladrão, a barba, o saco de presentes nas
                costas e uma mão estendendo um presente
  GorroNatal    o gorro para a cabeça dos bichinhos: 1 de largura na barra; a Pivot é o meio da barra
As lâmpadas da árvore e do varal são de três rótulos, Luz1, Luz2 e Luz3 (Neon), cada um numa peça só: a tela acende um de cada vez.

Rodar: python3 avenida/art/blender/build_all.py Natal"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Vector  # noqa: E402

import LojinhasKit as k  # noqa: E402
from Bichinhos import aim  # noqa: E402
from LojinhasKit import C  # noqa: E402

LIMITES = {"ArvoreNatal": 13000, "VaralNatal": 450, "BengalaDoce": 420, "BonecoNeve": 1100, "LadraoNoel": 3500, "GorroNatal": 200}
NEON = "Neon"

NEVE = C("F4F9FF")
PEDRA, PEDRA2 = C("A9B4CC"), C("76819F")
CASCA = C("845836")
PINHO = (C("1E764C"), C("2B8A54"), C("3FA05F"))  # as saias, de baixo para cima (o verde do Pinheiro)
PINHO_SOMBRA = C("155A40")
VERMELHO = C("E8303E")
OURO, BRILHO = C("FFC83D"), C("FFE066")
AZUL, ROXO = C("2F8BE6"), C("8A5BE0")
VERDE, FIO = C("2BA24C"), C("1D4D38")
PRETO, PRETO2, BRANCO = C("23252F"), C("3A3E4E"), C("FFFFFF")
PELE, ROSADO, BOCA, CABELO = C("F6C08E"), C("F08A6E"), C("8E2233"), C("6B3F24")
SACO, SACO2, LARANJA = C("B98148"), C("6E4524"), C("FF8A2A")
LUZES = (("Luz1", C("FFD75A")), ("Luz2", C("FF5F6D")), ("Luz3", C("63D2FF")))


class Enfeite(lp.Model):
    """Um lp.Model em que a sombra lisa atravessa a emenda entre duas cores: a listra vermelha e a branca da bengala dividem os mesmos
    pontos, mas cada cor é uma malha, e sem isso cada listra sairia chapada."""

    def __init__(self, name, view):
        super().__init__(name, limit=LIMITES.get(name, 9999), view=view, sharp=lp.ORGANIC_ANGLE)
        self.macios = set()
        self.duros = set()

    @staticmethod
    def lugar(co):
        return tuple(round(c, 3) for c in co)

    def macio(self, pontos):
        """Nestes pontos (studs) não há quina: a sombra é lisa em qualquer ângulo (a neve)."""
        self.macios |= {self.lugar(lp.ROBLOX_TO_BLENDER @ Vector(p)) for p in pontos}

    def duro(self, pontos):
        """Nestes pontos (studs) cada face fica com a sombra dela: o cristal lapidado."""
        self.duros |= {self.lugar(lp.ROBLOX_TO_BLENDER @ Vector(p)) for p in pontos}

    def realize(self):
        objects = super().realize()
        around = {}
        for o in objects:
            for p in o.data.polygons:
                for i in p.vertices:
                    around.setdefault(self.lugar(o.data.vertices[i].co), []).append((p.normal.copy(), p.area))
        quina = math.cos(self.sharp)
        for o in objects:
            corners = []
            for p in o.data.polygons:
                for i in p.vertices:
                    onde = self.lugar(o.data.vertices[i].co)
                    limite = 0.9999 if onde in self.duros else -0.6 if onde in self.macios else quina
                    n = sum((m * a for m, a in around[onde] if m.dot(p.normal) > limite), Vector((0, 0, 0)))
                    corners.append(tuple(n.normalized()) if n.length > 1e-9 else tuple(p.normal))
            o.data.normals_split_custom_set(corners)
        return objects


class Quadro:
    """Desenha num modelo com tudo girado e posto por uma matriz (a cabeça inclinada, a caixa de presente). Os métodos são os do lp.Model."""

    def __init__(self, m, matriz=None, pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
        self.m, self.t = m, matriz if matriz is not None else lp.place(pos, rot, scale)

    def quadro(self, pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
        return Quadro(self.m, self.t @ lp.place(pos, rot, scale))

    def forma(self, label, color, shape, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, material="", **kw):
        """Uma forma que já nasce virada para fora (pode ser aberta onde se enterra em outra)."""
        k.junta(self.m, label, color, shape, self.t @ lp.place(pos, rot, scale), material, **kw)

    def sphere(self, label, color, radius, pos=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), segments=12, rings=8, material=""):
        self.m.add(label, color, lp.shape_sphere, self.t @ lp.place(pos, rot), material, radius=radius, segments=segments, rings=rings, scale=scale)

    def dome(self, label, color, radius, height=None, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, segments=12, rings=3, material=""):
        """A cúpula sem o fundo, que fica enterrado."""
        h = radius if height is None else height
        arco = [(radius * math.cos(math.pi / 2 * i / rings), h * math.sin(math.pi / 2 * i / rings)) for i in range(rings)] + [(0, h)]
        self.forma(label, color, k.shape_torno, pos, rot, scale, material, perfil=arco, seg=segments)

    def torno(self, label, color, perfil, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, seg=12, topo=True, material=""):
        self.forma(label, color, k.shape_torno, pos, rot, scale, material, perfil=perfil, seg=seg, topo=topo)

    def torus(self, label, color, radius, tube, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, segments=16, tube_segments=6, material=""):
        self.m.add(label, color, lp.shape_torus, self.t @ lp.place(pos, rot, scale), material, radius=radius, tube=tube, segments=segments,
                   tube_segments=tube_segments)

    def grade(self, label, color, linhas, fechada=False, tampa0=False, tampa1=False, material=""):
        self.forma(label, color, k.shape_grade, material=material, linhas=linhas, fechada=fechada, tampa0=tampa0, tampa1=tampa1)


def volta(n, giro=0.0):
    return [2 * math.pi * i / n + giro for i in range(n)]


def roda(r, y, a):
    """O ponto a `a` radianos em volta do eixo Y (o mesmo sentido do lp.shape_lathe: +X, depois -Z)."""
    return (r * math.cos(a), y, -r * math.sin(a))


# ---------------------------------------------------------------------------
# peças que se repetem
# ---------------------------------------------------------------------------

def laco(q, label, color, tam, fino=False, pontas=True, material=""):
    """Um laço de fita gordinho olhando para -Z, com o nó na origem: as duas alças de gota, o nó e as duas pontas caindo."""
    seg = 5 if fino else 6
    gota = [(0.0, 0.0), (0.2, 0.3), (0.3, 0.72), (0, 1.0)] if fino else [(0.12, 0.05), (0.33, 0.55), (0.27, 0.9), (0, 1.04)]
    for s in (-1, 1):
        q.torno(label, color, [(r * tam, y * tam) for r, y in gota], rot=(0, 0, -s * 66), scale=(1, 1, 0.62), seg=seg, material=material)
        if pontas:
            ponta = [(0.05, 0.0), (0.2, -0.1), (0.48, -0.86), (0.27, -0.76), (0.13, -0.95)]
            q.forma(label, color, k.shape_placa, pos=(0, 0, 0.02 * tam), rot=(0, 180, 0), material=material, contorno=[(s * u * tam, v * tam) for u, v in ponta],
                    fundo=0.1 * tam, costas=False)
    q.sphere(label, color, 0.18 * tam, pos=(0, 0, -0.05 * tam), segments=5 if fino else 6, rings=3, material=material)


def shape_caixinha(bm, w, h, d, canto, y0=0.0, fundo=False, topo=True, chanfro=True):
    """Caixa em pé de cantos redondos (contorno de 8 lados) com a borda de cima chanfrada. fundo e topo: as faces que aparecem."""
    def anel(e, y):
        x, z, c = w / 2 - e, d / 2 - e, canto
        return [bm.verts.new((a, y, b)) for a, b in ((x, z - c), (x, -z + c), (x - c, -z), (-x + c, -z), (-x, -z + c), (-x, z - c), (-x + c, z), (x - c, z))]
    aneis = [anel(0, y0), anel(0, y0 + h - (canto if chanfro else 0))] + ([anel(canto * 0.8, y0 + h)] if chanfro else [])
    for a, b in zip(aneis, aneis[1:]):
        for i in range(8):
            bm.faces.new((a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i]))
    if topo:
        bm.faces.new(aneis[-1])
    if fundo:
        bm.faces.new(list(reversed(aneis[0])))


def shape_fita(bm, caminho, larg, alto):
    """Fita que acompanha um caminho [(z, y), ...] de um lado ao outro da caixa, de quina no meio (o brilho do cetim) e a beirada
    encostada na caixa."""
    linhas = []
    n = len(caminho)
    for i, (z, y) in enumerate(caminho):
        a, b = Vector(caminho[max(i - 1, 0)]), Vector(caminho[min(i + 1, n - 1)])
        t = (b - a).normalized()
        fora = Vector((-t.y, t.x)) * alto
        linhas.append([bm.verts.new(p) for p in ((-larg / 2, y, z), (0, y + fora.y, z + fora.x), (larg / 2, y, z))])
    for a, b in zip(linhas, linhas[1:]):
        for j in (0, 1):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))


def presente(q, w, h, d, cor, fita, rotulos=("Presente", "Fita"), tam_laco=None, fundo=False, fino=True, so_tampa=False):
    """Caixa de presente em pé na origem do quadro: o corpo, a tampa um pouco maior, a fita em cruz e o laço em cima. so_tampa: o
    corpo está enterrado (no saco) e só sobe um pouco acima do meio."""
    corpo, faixa = rotulos
    menor = min(w, d)
    tampa, canto, aba = 0.28 * h, 0.12 * menor, 0.04 * menor
    pe = 0.3 * h if so_tampa else 0.0
    q.forma(corpo, cor, shape_caixinha, w=w - 2 * aba, h=h - tampa + 0.01 - pe, d=d - 2 * aba, canto=canto, y0=pe, fundo=fundo, topo=False, chanfro=False)
    q.forma(corpo, cor, shape_caixinha, w=w, h=tampa, d=d, canto=canto, y0=h - tampa, fundo=True)
    e = 0.012 * menor
    for giro, lado in ((0, d / 2), (90, w / 2)):
        meia = [(-lado + aba - e, pe), (-lado + aba - e, h - tampa), (-lado - e, h - tampa), (-lado - e, h - canto), (-lado + canto * 0.8, h + e)][2 if so_tampa else 0:]
        q.forma(faixa, fita, shape_fita, rot=(0, giro, 0), caminho=meia + [(-z, y) for z, y in reversed(meia)], larg=0.24 * menor, alto=0.03 * menor)
    laco(q.quadro((0, h + 0.13 * menor, 0)), faixa, fita, tam_laco or 0.52 * menor, fino=fino, pontas=False)


def presente_redondo(q, r, h, cor, fita, rotulos=("Presente", "Fita"), seg=12):
    """A caixa de chapéu: redonda, com a tampa, a fita em cruz e o laço."""
    corpo, faixa = rotulos
    tampa, aba, c = 0.3 * h, 0.08 * r, 0.12 * r
    q.torno(corpo, cor, [(r - aba, 0), (r - aba, h - tampa)], seg=seg, topo=False)
    q.torno(corpo, cor, [(r - aba, h - tampa), (r, h - tampa), (r, h - c), (r - c, h)], seg=seg)
    e = 0.02 * r
    for giro in (0, 90):
        meia = [(-r + aba - e, 0.0), (-r + aba - e, h - tampa), (-r - e, h - tampa), (-r - e, h - c), (-r + c, h + e)]
        q.forma(faixa, fita, shape_fita, rot=(0, giro, 0), caminho=meia + [(-z, y) for z, y in reversed(meia)], larg=0.42 * r, alto=0.05 * r)
    laco(q.quadro((0, h + 0.22 * r, 0)), faixa, fita, 0.95 * r, pontas=False)


def shape_listras(bm, pts, raio, lados, por_listra, parte, giros=1.25, ponta=0.8):
    """A bengala de açúcar: um tubo pelos pontos `pts` com `lados` faixas em espiral, vermelhas (parte 0) e brancas (parte 1), cada uma
    com por_listra lados. O tubo dá `giros` voltas em volta de si mesmo de uma ponta à outra: a beirada da listra é a própria malha. A
    ponta de cima é redonda."""
    ps = [Vector(p) for p in pts]
    n = len(ps)
    ts = [(ps[min(i + 1, n - 1)] - ps[max(i - 1, 0)]).normalized() for i in range(n)]
    ate = [0.0]
    for a, b in zip(ps, ps[1:]):
        ate.append(ate[-1] + (b - a).length)
    lado = ts[0].cross(Vector((0, 0, 1))).normalized()
    aneis = []
    for i, (p, t) in enumerate(zip(ps, ts)):
        lado = (lado - t * lado.dot(t)).normalized()
        b = t.cross(lado)
        g = 2 * math.pi * giros * ate[i] / ate[-1]
        aneis.append([p + raio * (math.cos(2 * math.pi * j / lados + g) * lado + math.sin(2 * math.pi * j / lados + g) * b) for j in range(lados)])
    # a ponta redonda: mais um anel menor e o polo
    meio = sum(aneis[-1], Vector()) / lados
    aneis.append([meio + (p - meio) * 0.72 + ts[-1] * raio * ponta * 0.66 for p in aneis[-1]])
    polo = meio + ts[-1] * raio * ponta
    vs = {}

    def v(i, j):
        j %= lados
        if (i, j) not in vs:
            vs[(i, j)] = bm.verts.new(aneis[i][j])
        return vs[(i, j)]
    fim = None
    for j in range(lados):
        if (j // por_listra) % 2 != parte:
            continue
        for i in range(len(aneis) - 1):
            bm.faces.new((v(i, j), v(i, j + 1), v(i + 1, j + 1), v(i + 1, j)))
        fim = fim or bm.verts.new(polo)
        bm.faces.new((v(len(aneis) - 1, j), v(len(aneis) - 1, j + 1), fim))


def caminho_bengala(alto, volta_r, passos, arco=5):
    """A linha do meio de uma bengala em pé na origem, com o gancho para -X, e o alto do tubo sem contar a grossura."""
    reto = alto - volta_r
    pts = [(0, reto * i / passos, 0) for i in range(passos)]
    for i in range(arco + 1):
        a = math.radians(200 * i / arco)
        pts.append((-volta_r + volta_r * math.cos(a), reto + volta_r * math.sin(a), 0))
    return pts


# ---------------------------------------------------------------------------
# a árvore
# ---------------------------------------------------------------------------

class Saia:
    """Uma camada de galhos: um sino gordo de `pontas` gomos, cada gomo uma ponta de galho redonda que cai na beirada. S(a, s) dá o ponto
    da casca no ângulo a: s = 0 é a barra, s = 1 o alto."""
    # (s, raio, altura, quanto os gomos aparecem)
    PERFIL = [(0.0, 0.92, 0.0, 1.0), (0.09, 1.0, 0.07, 1.0), (0.24, 0.94, 0.19, 0.95), (0.72, 0.42, 0.68, 0.35), (1.0, 0.0, 1.0, 0.0)]

    def __init__(self, y, alto, raio, pontas, giro=0.0, fundo=0.17, queda=0.13):
        self.y, self.alto, self.raio, self.pontas, self.giro, self.fundo, self.queda = y, alto, raio, pontas, giro, fundo, queda * alto

    def gomo(self, a):
        """0 no vão entre dois galhos, 1 no meio do galho."""
        return abs(math.sin((a - self.giro) * self.pontas / 2)) ** 0.75

    def meio(self, i):
        return self.giro + 2 * math.pi * (i + 0.5) / self.pontas

    def vao(self, i):
        return self.giro + 2 * math.pi * i / self.pontas

    def linha(self, s):
        """(raio, altura, gomo) no ponto s do PERFIL, como a malha: reto de um anel a outro."""
        i = max(j for j in range(len(self.PERFIL) - 1) if self.PERFIL[j][0] <= max(s, 0) + 1e-9)
        a, b = self.PERFIL[i], self.PERFIL[i + 1]
        t = (s - a[0]) / (b[0] - a[0])
        return [p + (q - p) * t for p, q in zip(a[1:], b[1:])]

    def ponto(self, a, s, fora=0.0, macio=0.0):
        """O ponto da casca, `fora` para fora dela. macio: enche o vão entre os galhos (a neve não entra no fundo dele)."""
        r, y, g = self.linha(s)
        gomo = self.gomo(a)
        vao = (1 - (gomo ** 2 + macio) ** 0.5 / (1 + macio) ** 0.5) * g
        p = Vector(roda(self.raio * r * (1 - self.fundo * vao), self.y + self.alto * y + self.queda * vao, a))
        return tuple(p + self.normal(a, s) * fora) if fora else tuple(p)

    def normal(self, a, s):
        da, ds = 0.03, 0.08
        s0, s1 = max(s - ds, 0.0), min(s + ds, 0.98)
        u = Vector(self.ponto(a + da, s)) - Vector(self.ponto(a - da, s))
        v = Vector(self.ponto(a, s1)) - Vector(self.ponto(a, s0))
        return u.cross(v).normalized()


def saia(m, c, cor, passos=4, ate=1.0, miolo=None):
    """Desenha a camada: a casca de cima até o ponto `ate` (o resto fica dentro da camada de cima) e o avesso escuro, que quem está embaixo
    vê. miolo: (raio, altura) de onde o avesso termina, encostado no tronco."""
    n = c.pontas * passos
    angulos = volta(n, c.giro)
    q = Quadro(m)
    alturas = [p[0] for p in Saia.PERFIL if p[0] < ate - 1e-6]
    linhas = [[c.ponto(a, s) for a in angulos] for s in alturas]
    if ate >= 1:
        linhas.append([(0, c.y + c.alto, 0)] * n)
        topo = linhas.pop()[0]
        q.grade("Folha", cor, linhas, fechada=True)
        q.forma("Folha", cor, shape_ponta, anel=linhas[-1], topo=topo)
    else:
        linhas.append([c.ponto(a, ate) for a in angulos])
        q.grade("Folha", cor, linhas, fechada=True)
    # o avesso: da barra para dentro, subindo (o contorno perde os gomos no caminho)
    dentro = [roda(c.raio * 0.6, c.y + c.alto * 0.14, a) for a in angulos]
    avesso = [dentro, linhas[0]]
    if miolo:
        avesso.insert(0, [roda(miolo[0], miolo[1], a) for a in angulos])
    q.grade("Avesso", PINHO_SOMBRA, avesso, fechada=True)


def shape_ponta(bm, anel, topo):
    vs = [bm.verts.new(p) for p in anel]
    t = bm.verts.new(topo)
    for i in range(len(vs)):
        bm.faces.new((vs[i], vs[(i + 1) % len(vs)], t))


def shape_monte(bm, colunas, comeco, fim):
    """Uma almofada comprida: colunas de pontos (de baixo para cima) lado a lado, fechando num ponto em cada ponta."""
    vs = [[bm.verts.new(p) for p in c] for c in colunas]
    for a, b in zip(vs, vs[1:]):
        for i in range(len(a) - 1):
            bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    p, q = bm.verts.new(comeco), bm.verts.new(fim)
    for i in range(len(vs[0]) - 1):
        bm.faces.new((p, vs[0][i], vs[0][i + 1]))
        bm.faces.new((vs[-1][i], q, vs[-1][i + 1]))


def neve_na_saia(m, c, montes, semente, passos=7):
    """A neve pousada na barra da camada: `montes` = quantos galhos seguidos cada monte cobre (0: um montinho só no meio de um galho).
    Cada monte acompanha a casca, alto e largo no meio dos galhos e mais baixo nos vãos, com a borda de cima ondulada, e escorre em pingos
    redondos por cima da ponta do galho."""
    rng = random.Random(semente)
    galho, passo = 0, 2 * math.pi / c.pontas
    grosso = 0.045 * c.raio + 0.26
    for quantos in montes:
        n = max(quantos, 1)
        meia = 0.45 if quantos else 0.31  # quanto cobre do primeiro e do último galho, para cada lado
        a0, a1 = c.meio(galho) - meia * passo, c.meio(galho + n - 1) + meia * passo
        total = (n - 1) * passos + (passos if quantos else passos - 1)
        fase, forca = rng.uniform(0, 6.28), [rng.uniform(0.85, 1.12) if quantos else 0.72 for _ in range(n)]
        colunas = []
        for j in range(total):
            # as colunas mais juntas nas duas pontas do monte, que são redondas
            t = (j + 1) / (total + 1)
            aperta = 0.32 / n
            a = a0 + (a1 - a0) * (t - aperta * math.sin(2 * math.pi * t) / (2 * math.pi) * (1 if n == 1 else 1.6))
            x = (a - a0) / passo  # em galhos
            i = min(max(int((a - c.vao(galho)) / passo), 0), n - 1)
            beira = math.sqrt(max(1 - abs(2 * (a - a0) / (a1 - a0) - 1) ** (2.2 + 2.4 * (n - 1)), 0))
            g = (c.gomo(a) ** 2 * 0.9 + 0.1) ** 0.5
            cheio = beira * (forca[i] * g + (1 - g) * 0.9) * (0.42 + 0.58 * g)
            alto = 0.05 + 0.25 * cheio + 0.02 * math.sin(4.7 * x + fase) * beira
            baixo = 0.06 * (1 - g * beira)
            pinga = beira * g * g * (0.62 + 0.36 * math.sin(6.6 * x + 2 * fase)) * grosso
            col = []
            for t, fora in ((0.0, -0.08), (0.16, 0.6), (0.5, 1.0), (0.84, 0.7), (1.0, None)):
                p = Vector(c.ponto(a, baixo + (alto - baixo) * t, -0.12 if fora is None else grosso * (0.35 + 0.65 * beira) * fora, macio=0.12))
                col.append(tuple(p - Vector((0, pinga * max(1 - t / 0.5, 0), 0))))
            colunas.append(col)
        m.macio(p for col in colunas for p in col)
        k.junta(m, "Neve", NEVE, shape_monte, None, colunas=colunas, comeco=c.ponto(a0, 0.08, -0.06), fim=c.ponto(a1, 0.08, -0.06))
        galho += n


def bola(m, label, color, c, a, s, r, seg):
    """Uma bola de Natal encostada na casca, com o quarto de trás dentro da folha."""
    p, n = Vector(c.ponto(a, s)), c.normal(a, s)
    q = Quadro(m, pos=tuple(p + n * r * 0.45), rot=aim(n))
    arco = [(-0.5, 0.87), (0.08, 0.997), (0.62, 0.785), (0.92, 0.39), (1.0, 0)] if seg > 10 else [(-0.4, 0.917), (0.3, 0.954), (0.8, 0.6), (1.0, 0)]
    q.torno(label, color, [(r * x, r * y) for y, x in arco], seg=seg)


# o contorno da lampadinha (raio, altura), de cima para a ponta: o das pequenas e o das grandes
GOTA = ([(0.45, -0.1), (1.0, 0.75), (0.74, 1.6), (0, 1.95)], [(0.42, -0.1), (0.9, 0.42), (0.97, 1.05), (0.64, 1.68), (0, 1.95)])


def lampada(m, i, pos, r, para=(0, -1, 0), seg=7):
    """Uma lampadinha redonda acesa, do grupo i, pendurada em pos e apontando para `para`."""
    label, cor = LUZES[i % 3]
    Quadro(m, pos=pos, rot=aim(para)).torno(label, cor, [(x * r, y * r) for x, y in GOTA[seg > 6]], seg=seg, material=NEON)


CAMADAS = [
    # y da ponta, altura, raio, galhos, os vãos com laço (nas camadas sem festão), quantos galhos cada monte de neve cobre
    (6.6, 9.2, 8.5, 10, (), (2, 1, 3, 0, 2, 1)),
    (11.4, 8.6, 7.3, 9, (1, 4, 7), (1, 2, 0, 3, 1, 1)),
    (15.9, 7.9, 6.15, 8, (), (2, 0, 1, 3, 1)),
    (20.0, 7.1, 5.0, 7, (0, 2, 5), (1, 3, 0, 2)),
    (23.8, 6.2, 3.9, 6, (), (2, 1, 2, 0)),
    (27.2, 5.8, 2.8, 5, (1, 3), (1, 2, 1, 0)),
]
BASE = dict(d=22.0, y=1.0)


def base_da_arvore(m):
    q = Quadro(m)
    r = BASE["d"] / 2
    pedras, passos = 18, 3
    n = pedras * passos
    aneis = []
    for t, larg in ((0.0, 0.7), (0.3, 1.0), (0.75, 1.0)):
        linha = []
        for j in range(n):
            gordo = math.sin(math.pi * (j % passos) / passos) ** 0.5
            linha.append(roda(r - 0.85 + (0.32 + 0.42 * gordo) * larg, t, 2 * math.pi * j / n))
        aneis.append(linha)
    q.grade("Pedra", PEDRA, aneis, fechada=True)
    # a neve: o topo liso em y = 1, a beirada redonda e a barra escorrida em pingos por cima das pedras
    n = 32
    def pinga(a):
        return 0.5 + 0.5 * math.sin(5 * a) * math.sin(13 * a + 1.0)
    ang = volta(n)
    linhas = [[roda(r - 0.35, 0.72 - 0.42 * pinga(a), a) for a in ang], [roda(r, 0.72 - 0.36 * pinga(a), a) for a in ang],
              [roda(r - 0.02, 0.88, a) for a in ang], [roda(r - 0.3, BASE["y"], a) for a in ang]]
    q.grade("Neve", NEVE, linhas, fechada=True, tampa1=True)


def tronco(m):
    perfil = [(1.2, 1.6), (1.02, 2.8), (0.98, 5.0), (1.1, 8.2)]
    k.junta(m, "Tronco", CASCA, k.shape_grade, None, linhas=[[roda(r * (1 + (0.085 - 0.02 * i) * math.cos(5 * a)), y, a) for a in volta(15)]
                                                            for i, (r, y) in enumerate(perfil)], fechada=True)
    # o montinho de neve em volta do pé
    Quadro(m).torno("Neve", NEVE, [(3.5, 0.97), (3.25, 1.32), (2.5, 1.78), (1.7, 2.02), (0.9, 2.08)], seg=16, topo=False)


def contorno_estrela(fora, dentro):
    """Estrela de cinco pontas, de pé, com as pontas redondas (três pontos em cada uma)."""
    pts = []
    for i in range(5):
        a = math.pi / 2 + 2 * math.pi * i / 5
        pts += [(fora * e * math.cos(a + d), fora * e * math.sin(a + d)) for d, e in ((-0.07, 0.91), (0, 1.0), (0.07, 0.91))]
        pts.append((dentro * math.cos(a + math.pi / 5), dentro * math.sin(a + math.pi / 5)))
    return pts


def shape_estrela(bm, pts, camadas, bico=None):
    """Uma estrela gorda, igual na frente e atrás. camadas = [(tamanho, w), ...] do meio da grossura para fora. Sem bico, a moldura: a
    beirada toda, aberta no meio. Com bico (o w da ponta estufada), só o relevo de cada lado, que nasce de dentro da moldura."""
    n = len(pts)
    costas, frente = [[[bm.verts.new((x * e, y * e, s * w)) for x, y in pts] for e, w in camadas] for s in (-1, 1)]
    filas = [frente, list(reversed(costas))]
    if bico is None:
        filas = [filas[1] + filas[0]]
    for voltas in filas:
        for a, b in zip(voltas, voltas[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if bico is not None:
        f, c = bm.verts.new((0, 0, bico)), bm.verts.new((0, 0, -bico))
        for i in range(n):
            bm.faces.new((frente[-1][i], frente[-1][(i + 1) % n], f))
            bm.faces.new((costas[-1][(i + 1) % n], costas[-1][i], c))


def estrela(m):
    """A estrela dourada (até y = 38), gorda, com a de dentro em relevo e acesa dos dois lados, e o copinho que a prende na ponta da
    árvore. A acesa não pisca: é de um rótulo só dela."""
    q = Quadro(m, pos=(0, 35.0, 0))
    pts = contorno_estrela(3.0, 1.55)
    q.forma("Estrela", OURO, shape_estrela, pts=pts, camadas=[(1.0, 0.32), (0.7, 0.7)])
    q.forma("EstrelaBrilho", BRILHO, shape_estrela, pts=pts, camadas=[(0.72, 0.62), (0.66, 0.92)], bico=1.12, material=NEON)
    q.torno("Estrela", OURO, [(0.6, -2.9), (0.95, -2.35), (0.66, -1.6), (0.4, -0.9)], seg=12, topo=False)


def arvore():
    m = Enfeite("ArvoreNatal", view=(0.55, 0.3, 1.4))
    for label, _ in LUZES:
        m.separate(label)
    m.pivot()
    base_da_arvore(m)
    tronco(m)
    camadas = [Saia(y, alto, raio, pontas, giro=0.35 * i) for i, (y, alto, raio, pontas, _, _) in enumerate(CAMADAS)]
    luz = 0
    for i, c in enumerate(camadas):
        ultima = i == len(camadas) - 1
        _, _, _, _, lacos, montes = CAMADAS[i]
        saia(m, c, PINHO[i // 2], passos=5 if i < 2 else 4, ate=1.0 if ultima else 0.72, miolo=(0.9, c.y + 1.7) if i == 0 else None)
        neve_na_saia(m, c, montes, semente=11 + i, passos=(11, 7, 6, 5, 5, 5)[i])  # a de baixo fica na altura dos olhos
        for g in range(c.pontas):  # a lampadinha pendurada na ponta de cada galho
            p = c.ponto(c.meio(g), 0.0)
            lampada(m, luz, (p[0] * 1.02, p[1] + 0.08 - 0.028 * c.raio, p[2] * 1.02), 0.44 - 0.03 * i, seg=(7, 7, 6, 6, 5, 5)[i])
            luz += 1
        festao = i % 2 == 0
        if festao:  # em ondas, preso nos vãos (nas bolas) e com a barriga por cima de cada galho
            passos = (7, 0, 6, 0, 5)[i]
            pts = []
            for j in range(c.pontas * passos):
                onda = math.cos(2 * math.pi * j / passos)
                pts.append(c.ponto(c.vao(0) + 2 * math.pi * j / passos / c.pontas, 0.415 + 0.05 * onda, 0.2 + 0.07 * onda))
            m.loop("Festao", OURO, pts, 0.27 - 0.02 * i, normal=(0, 1, 0), segments=3)
        for g in range(c.pontas):
            a = c.vao(g)
            if g in lacos:
                n = c.normal(a, 0.3)
                frente = Quadro(m, pos=c.ponto(a, 0.32, 0.25), rot=(0, math.degrees(a) - 90, 0))
                laco(frente.quadro(rot=(math.degrees(math.asin(n.y)) * 0.6, 0, 0)), "Laco", VERMELHO, 1.55 - 0.13 * i)
            else:
                label, cor = (("Bola", VERMELHO), ("Bola2", OURO), ("Bola3", AZUL))[(g + i // 2) % 3]
                bola(m, label, cor, c, a, 0.35 if festao else 0.29, (0.86, 0.82, 0.72, 0.62, 0.52, 0.44)[i], (11, 11, 9, 8, 8, 8)[i])
    # o capuz de neve no alto, onde os varais se prendem
    c, n = camadas[-1], 15
    capuz = [[c.ponto(a, s + 0.045 * math.cos(5 * a) + 0.02 * math.sin(3 * a), fora) for a in volta(n)]
             for s, fora in ((0.6, -0.08), (0.63, 0.17), (0.7, 0.26), (0.93, 0.2))]
    Quadro(m).grade("Neve", NEVE, capuz, fechada=True)
    estrela(m)
    presentes(m)
    return m


def chao(ang, r, giro=0):
    """O quadro em cima da base, no ângulo da praça (x = r cos a, z = r sin a: +Z é 90) e a r do meio."""
    a = math.radians(ang)
    return dict(pos=(r * math.cos(a), BASE["y"], r * math.sin(a)), rot=(0, giro, 0))


def presentes(m):
    """Os presentes em volta do tronco; o setor de 50 graus em volta de +Z fica livre para o Ladrão Noel."""
    # ângulo, raio, (largura, altura, fundo), giro, cores
    for ang, r, (w, h, d), giro, cor, fita in (
            (40, 6.7, (3.3, 2.7, 3.3), 25, VERMELHO, OURO),
            (8, 6.6, (2.3, 3.9, 2.3), -12, AZUL, NEVE),
            (164, 6.8, (2.5, 4.1, 2.5), 18, ROXO, OURO),
            (201, 6.6, (3.7, 2.0, 2.9), 62, VERMELHO, NEVE),
            (268, 6.7, (3.2, 3.0, 3.2), 33, AZUL, OURO),
            (301, 7.2, (2.2, 1.7, 2.2), -20, ROXO, NEVE)):
        presente(Quadro(m, **chao(ang, r, giro)), w, h, d, cor, fita, fino=False)
    presente_redondo(Quadro(m, **chao(134, 6.5, 20)), 1.75, 2.0, AZUL, OURO)
    presente_redondo(Quadro(m, **chao(234, 6.7, 10)), 1.45, 2.9, OURO, VERMELHO)
    presente_redondo(Quadro(m, **chao(336, 6.6, 35)), 1.85, 1.7, VERMELHO, OURO)
    # a bengala doce encostada no presente vermelho da frente
    pts = caminho_bengala(4.1, 0.62, 6)
    q = Quadro(m, **chao(17, 8.35, 62)).quadro(rot=(0, 0, 17))
    for parte, cor in ((0, VERMELHO), (1, NEVE)):
        q.forma("Bengala", cor, shape_listras, pts=pts, raio=0.27, lados=6, por_listra=1, parte=parte)


# ---------------------------------------------------------------------------
# o varal, a bengala doce e o gorro
# ---------------------------------------------------------------------------

VARAL = dict(comeco=(1.2, 31.0), fim=(41.6, 10.0), barriga=4.0, lampadas=14, raio=0.4)


def fio(t):
    """O fio do varal no ponto t (0 a 1): a reta do alto da árvore ao poste com a barriga, que é maior perto do poste."""
    (x0, y0), (x1, y1) = VARAL["comeco"], VARAL["fim"]
    return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t - 4 * VARAL["barriga"] * t * (1 - t), 0)


def varal():
    m = Enfeite("VaralNatal", view=(0.35, 0.05, -1.4))
    for label, _ in LUZES:
        m.separate(label)
    m.pivot()
    q = Quadro(m)
    n, r = 13, 0.075
    linhas = []
    for i in range(n + 1):
        p, a, b = Vector(fio(i / n)), Vector(fio(max(i / n - 0.01, 0))), Vector(fio(min(i / n + 0.01, 1)))
        t = (b - a).normalized()
        cima = Vector((-t.y, t.x, 0))
        linhas.append([tuple(p + r * (math.cos(g) * cima + math.sin(g) * Vector((0, 0, 1)))) for g in volta(3, math.pi)])
    q.grade("Fio", FIO, linhas, fechada=True)
    for i in range(VARAL["lampadas"]):
        x, y, _ = fio(0.05 + 0.875 * i / (VARAL["lampadas"] - 1))
        rr = VARAL["raio"]
        q.torno(LUZES[i % 3][0], LUZES[i % 3][1], [(0, -1.8 * rr), (0.84 * rr, -1.32 * rr), (0.94 * rr, -0.42 * rr), (0, 0.06 * rr)], pos=(x, y, 0), seg=6,
                material=NEON)
    return m


def monte_de_neve(q, r, h, seg=9, giro=0.0):
    """Um montinho de neve redondo no chão, um pouco torto."""
    linhas = []
    for e, y in ((1.0, 0.0), (0.86, 0.55), (0.5, 0.92)):
        linhas.append([(r * e * (1 + 0.09 * math.sin(2 * a + giro)) * math.cos(a), h * y, -r * e * (1 + 0.09 * math.sin(2 * a + giro)) * math.sin(a)) for a in volta(seg)])
    q.m.macio(tuple(q.t @ Vector(p)) for linha in linhas[1:] for p in linha)
    q.grade("Neve", NEVE, linhas, fechada=True)
    q.forma("Neve", NEVE, shape_ponta, anel=linhas[-1], topo=(0, h, 0))


def bengala():
    m = Enfeite("BengalaDoce", view=(0.35, 0.3, -1.4))
    m.pivot()
    q = Quadro(m)
    r = 0.36
    pts = caminho_bengala(6.0 - r, 0.92, 6, arco=10)
    q = Quadro(m, pos=(0.55, 0, 0))
    for parte, cor in ((0, VERMELHO), (1, NEVE)):
        q.forma("Bengala", cor, shape_listras, pts=pts, raio=r, lados=8, por_listra=2, parte=parte, giros=1.4)
    monte_de_neve(Quadro(m, pos=(0.5, 0, 0)), 1.15, 0.72, seg=11)
    laco(q.quadro((0, 2.75, -r - 0.1)), "Laco", VERDE, 0.95, fino=True, pontas=False)
    for s in (-1, 1):  # as pontas da fita, por baixo do nó: a frente e as costas
        for z, para in ((0.0, -1), (0.004, 1)):
            q.forma("Laco", VERDE, k.shape_grade, pos=(0, 2.7, z - r - 0.1), linhas=[[(s * 0.03, 0, 0), (s * 0.24, 0, 0)], [(s * 0.2, -0.78, 0), (s * 0.52, -0.62, 0)]],
                    para=(0, 0, para))
    return m


def gorro_mole(q, label, color, centros, seg, topo=True):
    """O gorro caindo para o lado: anéis de raio r em volta de um caminho [(x, y, z, r), ...], cada um virado para o rumo do caminho."""
    ps = [Vector(c[:3]) for c in centros]
    linhas = []
    for i, (p, c) in enumerate(zip(ps, centros)):
        t = (ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]).normalized() if i else Vector((0, 1, 0))
        lado = Vector((0, 0, 1)).cross(t).normalized() * -1  # começa em +X, como a roda()
        frente = t.cross(lado)
        linhas.append([tuple(p + c[3] * (math.cos(a) * lado + math.sin(a) * frente)) for a in volta(seg)])
    q.m.macio(tuple(q.t @ Vector(p)) for linha in linhas for p in linha)
    q.grade(label, color, linhas, fechada=True, tampa1=topo)


def rolo(q, label, color, pts, seg, tampas=False, macio=False):
    """Um rolinho de grossura variável por [(x, y, z, raio), ...]; sem tampas, as pontas ficam enterradas (a manga, a corda)."""
    ps = [Vector(p[:3]) for p in pts]
    linhas, u = [], None
    for i, p in enumerate(ps):
        t = (ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]).normalized()
        u = t.cross(Vector((0, 1, 0))) if u is None else u - t * u.dot(t)
        u.normalize()
        v = t.cross(u)
        linhas.append([tuple(p + pts[i][3] * (math.cos(a) * u + math.sin(a) * v)) for a in volta(seg)])
    if macio:
        q.m.macio(tuple(q.t @ Vector(p)) for linha in linhas for p in linha)
    q.grade(label, color, linhas, fechada=True, tampa0=tampas, tampa1=tampas)


def pelo(q, label, color, raio, tubo, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, tufos=10, lados=4, forca=0.12, arco=None):
    """O pelo branco da roupa: um pneuzinho de tufos, de sombra lisa, aberto por dentro (o lado que encosta no pano).
    arco: só este pedaço da volta, em graus (0 é +X, 90 a frente)."""
    n = tufos * 2
    angulos = [math.radians(arco[0] + (arco[1] - arco[0]) * j / n) for j in range(n + 1)] if arco else volta(n)
    linhas = []
    for g in volta(lados, math.pi / lados - math.pi):  # começa e acaba nos dois cantos de dentro
        linha = []
        for j, a in enumerate(angulos):
            t = tubo * (1 - forca * (j % 2))
            linha.append(roda(raio + t * math.cos(g), t * math.sin(g), a))
        linhas.append(linha)
    lugar = q.t @ lp.place(pos, rot, scale)
    q.m.macio(tuple(lugar @ Vector(p)) for linha in linhas for p in linha)
    q.forma(label, color, k.shape_grade, pos, rot, scale, linhas=linhas, fechada=not arco)


def gorro():
    """1 de largura na barra; a Pivot é o meio da barra (onde assenta na cabeça)."""
    m = Enfeite("GorroNatal", view=(0.7, 0.35, -1.3))
    m.pivot()
    q = Quadro(m)
    pelo(q, "Pele", NEVE, 0.412, 0.125, tufos=6, forca=0.08)
    # o fundo, para o gorro não ficar furado numa cabeça menor que ele
    q.grade("Pele", NEVE, [[(0.34 * math.cos(a), -0.084, 0.34 * math.sin(a)) for a in volta(8)]], tampa1=True)
    gorro_mole(q, "Gorro", VERMELHO, [(0, 0.02, 0, 0.41), (0.0, 0.3, 0.01, 0.325), (0.08, 0.52, 0.03, 0.2), (0.25, 0.6, 0.05, 0.115), (0.42, 0.46, 0.05, 0.07)], seg=8,
               topo=False)
    q.sphere("Pele", NEVE, 0.13, pos=(0.44, 0.4, 0.05), segments=7, rings=4)
    return m


# ---------------------------------------------------------------------------
# os dois personagens
# ---------------------------------------------------------------------------

def casca(c, h, lon, lat, fora=0.0):
    """O ponto do elipsoide (centro c, meios-eixos h) a `lon` graus da frente (para +X) e `lat` graus para cima, `fora` para fora."""
    lo, la = math.radians(lon), math.radians(lat)
    p = Vector((h[0] * math.sin(lo) * math.cos(la), h[1] * math.sin(la), -h[2] * math.cos(lo) * math.cos(la)))
    n = Vector((p.x / h[0] ** 2, p.y / h[1] ** 2, p.z / h[2] ** 2)).normalized()
    return tuple(Vector(c) + p + n * fora)


def mascara(q, label, color, c, h, volta_toda, baixo, cima, n=24, grossa=0.05, largura=105):
    """A máscara de ladrão: a faixa que acompanha a cabeça entre baixo(lon) e cima(lon), de beirada enterrada. volta_toda: dá a volta na
    cabeça; senão, vai até `largura` graus de cada lado."""
    lons = [180 - 360 * i / n for i in range(n)] if volta_toda else [largura - 2 * largura * i / n for i in range(n + 1)]
    linhas = []
    for t, fora in ((0, -0.03), (0.1, grossa), (0.9, grossa), (1, -0.03)):
        linhas.append([casca(c, h, a, baixo(a) + (cima(a) - baixo(a)) * t, fora) for a in lons])
    q.grade(label, color, linhas, fechada=volta_toda)


def olho(q, c, h, lon, lat, r, em_pe=1.22, olhar=(0.0, 0.0), saltado=0.1, seg=12, leve=False):
    """Olho de desenho na cabeça (elipsoide c, h), a lon e lat graus: a bola branca rasa, a pupila grande e o brilhinho, desenhados na
    casca. olhar: quanto a pupila sai do meio, em raios."""
    p = Vector(casca(c, h, lon, lat))
    f = q.quadro(tuple(p), rot=(math.degrees(math.asin(Vector(casca((0, 0, 0), (1, 1, 1), lon, lat)).y)) * 0.8, -lon * 0.85, 0))
    a, b = r, r * em_pe

    def na_bola(x, y, fora):
        z = max(1 - (x / a) ** 2 - (y / b) ** 2, 0) ** 0.5
        return (x, y, -saltado * z - fora)

    def disco(label, cor, x0, y0, rx, ry, n, fora, enterra):
        ang = volta(n, math.pi / 2)
        beira = [na_bola(x0 + rx * math.cos(t), y0 + ry * math.sin(t), fora) for t in ang][::-1]
        fundo = [(x, y, z + enterra) for x, y, z in beira]
        if enterra:
            f.grade(label, cor, [fundo, beira], fechada=True)
        f.forma(label, cor, shape_ponta, anel=beira, topo=na_bola(x0, y0, fora + 0.01))

    ang = volta(seg)[::-1]
    f.grade("Olho", BRANCO, [[(a * math.cos(t), b * math.sin(t), 0.12) for t in ang], [(a * math.cos(t), b * math.sin(t), -0.02) for t in ang],
                             [na_bola(a * 0.72 * math.cos(t), b * 0.72 * math.sin(t), 0) for t in ang]], fechada=True)
    f.forma("Olho", BRANCO, shape_ponta, anel=[na_bola(a * 0.72 * math.cos(t), b * 0.72 * math.sin(t), 0) for t in ang], topo=na_bola(0, 0, 0))
    x, y = olhar[0] * a, olhar[1] * b
    disco("Mascara", PRETO, x, y, a * 0.6, b * 0.62, seg - 2, 0.01 if leve else 0.03, 0 if leve else 0.03)
    disco("Olho", BRANCO, x + a * 0.2, y + b * 0.24, a * 0.21, a * 0.21, 6, 0.022 if leve else 0.045, 0)


def no_perfil(perfil, y):
    """O raio de um torno [(r, y), ...] na altura y."""
    (r0, y0), (r1, y1) = next((u, v) for u, v in zip(perfil, perfil[1:]) if u[1] <= y <= v[1])
    return r0 + (r1 - r0) * (y - y0) / (y1 - y0)


def shape_cifrao(bm, alto, curva, larg, plano):
    """O $ gordinho em pé (w para a frente), deitado na barriga do saco: curva(x, y) = quanto ela já recuou ali. plano: sem as beiradas,
    para o pequeno."""
    s = [(0.27, 0.23), (0.1, 0.34), (-0.13, 0.33), (-0.27, 0.19), (-0.17, 0.05), (0.17, -0.05), (0.27, -0.19), (0.13, -0.33), (-0.1, -0.34), (-0.27, -0.23)]
    k.shape_traco(bm, [(x * alto, y * alto) for x, y in s], False, larg * alto, 0.08 * alto, ponta=2, plano=plano)
    k.shape_traco(bm, [(0, y * alto) for y in ((-0.5, -0.33, 0.2, 0.5) if plano else (-0.5, -0.2, 0.2, 0.5))], False, 0.11 * alto, 0.06 * alto, ponta=2, plano=True)
    for v in bm.verts:
        v.co.z -= curva(v.co.x, v.co.y)


def cifrao(q, label, color, alto, curva, larg=0.16, plano=False):
    """O $ olhando para -Z, com o meio na origem."""
    q.forma(label, color, shape_cifrao, rot=(0, 180, 0), alto=alto, curva=curva, larg=larg, plano=plano)


def boneco():
    m = Enfeite("BonecoNeve", view=(0.5, 0.25, -1.4))
    m.pivot()
    q = Quadro(m)
    # as bolas do corpo num torno só, com a cintura entre elas, e a cabeça, que vai até debaixo do gorro
    corpo = [(1.36, 0.25), (1.47, 0.9), (1.3, 1.5), (0.96, 1.93), (1.08, 2.4), (0.95, 2.95), (0.6, 3.3)]
    q.torno("Neve", NEVE, corpo, seg=13, topo=False)
    c, h = (0, 4.02, 0), (0.94, 0.88, 0.92)
    q.torno("Neve", NEVE, [(h[0] * math.cos(math.radians(a)), h[1] * math.sin(math.radians(a))) for a in (-62, -36, -12, 12, 36, 60)], pos=c, scale=(1, 1, h[2] / h[0]),
            seg=14, topo=False)
    # a cara: a máscara com os olhos, a cenoura e o sorriso de carvão
    mascara(q, "Mascara", PRETO, c, h, True, lambda a: 2 - 15 * max(math.cos(math.radians(a)), 0) ** 2 + 10 * math.exp(-(a / 9) ** 2),
            lambda a: 14 + 13 * max(math.cos(math.radians(a)), 0) ** 2 - 4 * math.exp(-(a / 10) ** 2), n=16)
    for s in (-1, 1):
        olho(q, c, h, 22 * s, 9, 0.19, olhar=(-0.12 * s, 0.05), seg=10, leve=True)
        for lon, lat in ((33, -22), (12, -33)):
            q.torno("Mascara", PRETO, [(0.1, -0.01), (0, 0.065)], pos=casca(c, h, lon * s, lat), rot=aim(Vector(casca((0, 0, 0), h, lon * s, lat))), seg=5)
    q.torno("Cenoura", LARANJA, [(0.17, -0.05), (0.13, 0.4), (0, 0.8)], pos=(0, 3.93, -0.9), rot=(-80, 0, 0), seg=7)
    for y, z in ((2.6, -1.0), (1.52, -1.26), (1.02, -1.43)):
        q.torno("Mascara", PRETO, [(0.16, -0.05), (0.12, 0.09)], pos=(0, y, z), rot=(-90, 0, 0), seg=6)
    # o gorro preto de ladrão, com a dobra
    t = q.quadro((0, 4.46, 0), rot=(-5, 0, 6))
    t.torno("Mascara", PRETO, [(0.86, 0.1), (0.83, 0.48), (0.55, 0.86), (0, 1.03)], seg=12)
    pelo(t, "Dobra", PRETO2, 0.84, 0.19, pos=(0, 0.12, 0), tufos=6, forca=0.0)
    # o cachecol listrado (gomos vermelhos e brancos) e a ponta caindo na frente
    n = 16
    aneis = [[roda(0.79 + 0.27 * math.cos(g), 3.24 + 0.2 * math.sin(g) + 0.05 * math.sin(a), a) for g in volta(4, -0.75 * math.pi)] for a in volta(n)]
    cai = []
    for i in range(5):  # a ponta acompanha a barriga, com as beiradas encostadas nela
        y = 3.12 - 0.27 * i
        r = no_perfil(corpo, y)
        xs = [0.36 + 0.03 * i + e * 0.2 for e in (1, 0, -1)]
        cai.append([(x, y, -math.sqrt(r * r - x * x) - fora) for x, fora in zip(xs, (0.05, 0.13, 0.03))])
    q.m.macio(p for anel in aneis for p in anel)
    for parte, cor in ((0, VERMELHO), (1, NEVE)):
        for j in range(n):
            if (j // 2) % 2 == parte:
                q.grade("Cachecol", cor, [aneis[(j + 1) % n], aneis[j]])
        for i in range(4):
            if i % 2 == parte:
                q.grade("Cachecol", cor, [cai[i + 1], cai[i]])
    # os braços de galho; o de +X segura o saquinho de dinheiro
    rolo(q, "Galho", CASCA, [(0.95, 2.55, 0, 0.12), (1.45, 2.75, -0.25, 0.09), (1.74, 2.6, -0.55, 0.08)], 4)
    rolo(q, "Galho", CASCA, [(-0.95, 2.55, 0, 0.12), (-1.5, 2.95, -0.1, 0.09), (-1.95, 3.5, -0.15, 0.07)], 4, tampas=True)
    rolo(q, "Galho", CASCA, [(-1.5, 2.95, -0.1, 0.08), (-2.0, 3.1, -0.22, 0.06)], 4, tampas=True)
    s = q.quadro((1.74, 1.42, -0.57))
    perfil = [(0.32, 0.0), (0.54, 0.2), (0.55, 0.52), (0.34, 0.9), (0.15, 1.04), (0.31, 1.3)]
    s.quadro(rot=(0, 90 / 7, 0)).torno("Saco", SACO, perfil, seg=7)  # com uma face reta para a frente, onde deita o $
    pelo(s, "Galho", CASCA, 0.16, 0.07, pos=(0, 1.04, 0), tufos=3, forca=0.0)
    cifrao(s.quadro((0, 0.4, 0.012)), "Cifrao", VERDE, 0.56, lambda x, y: -math.cos(math.pi / 7) * no_perfil(perfil, y + 0.4), plano=True)
    monte_de_neve(q, 1.8, 0.45, seg=9)
    return m


CABECA = ((0, 3.32, -0.05), (0.98, 0.88, 0.92))


def ladrao():
    m = Enfeite("LadraoNoel", view=(0.5, 0.25, -1.4))
    m.pivot()
    q = Quadro(m)
    # as botas pretas com a barra de pelo e as pernas
    for s in (-1, 1):
        b = q.quadro((0.46 * s, 0, -0.06), rot=(0, -9 * s, 0))
        b.dome("Bota", PRETO, 0.4, 0.44, pos=(0, 0, -0.14), scale=(0.95, 1, 1.4), segments=10, rings=3)
        b.torno("Bota", PRETO, [(0.31, 0.2), (0.31, 1.05)], pos=(0, 0, 0.04), seg=10, topo=False)
        pelo(b, "Pele", NEVE, 0.29, 0.14, pos=(0, 0.7, 0.04), tufos=5)
    # o casaco gordinho, com a barra, a frente e a gola de pelo
    achata = (1, 1, 0.92)
    corpo = [(0.5, 0.92), (0.98, 0.94), (1.12, 1.18), (1.14, 1.55), (1.03, 1.95), (0.83, 2.3), (0.5, 2.6)]
    q.torno("Casaco", VERMELHO, corpo, scale=achata, seg=16, topo=False)
    pelo(q, "Pele", NEVE, 1.02, 0.17, pos=(0, 0.98, 0), scale=achata, tufos=10)
    pelo(q, "Pele", NEVE, 0.56, 0.18, pos=(0, 2.52, 0), scale=achata, tufos=5, arco=(140, 400))

    def raio(y):
        i = max(j for j in range(1, len(corpo) - 1) if corpo[j][1] <= y)
        (r0, y0), (r1, y1) = corpo[i], corpo[i + 1]
        return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
    for ys in ((1.02, 1.4), (1.7, 1.95, 2.3, 2.5)):
        tira = [[(x, y, -0.92 * math.sqrt((raio(y) + d) ** 2 - x * x)) for x, d in ((0.17, -0.04), (0.12, 0.055), (-0.12, 0.055), (-0.17, -0.04))] for y in ys]
        q.grade("Pele", NEVE, tira)
    # o cinto com a fivela
    q.torno("Bota", PRETO, [(1.1, 1.38), (1.195, 1.42), (1.175, 1.7), (1.07, 1.74)], scale=achata, seg=16, topo=False)
    m.loop("Fivela", OURO, [(x, y, -1.1) for x, y in ((0.27, 1.37), (0.27, 1.75), (-0.27, 1.75), (-0.27, 1.37))], 0.065, normal=(0, 0, -1), segments=4)
    rolo(q, "Fivela", OURO, [(0.0, 1.56, -1.12, 0.05), (0.25, 1.56, -1.1, 0.05)], 4, tampas=True)
    cabeca(q)
    # o braço de +X estendendo o presente
    rolo(q, "Casaco", VERMELHO, [(0.6, 2.3, 0.02, 0.24), (0.9, 2.18, -0.05, 0.27), (1.13, 1.96, -0.3, 0.26), (1.14, 1.85, -0.8, 0.22)], 8)
    pelo(q, "Pele", NEVE, 0.2, 0.12, pos=(1.14, 1.84, -0.82), rot=(84, 0, 0), tufos=5)
    q.sphere("Bota", PRETO, 0.25, pos=(1.14, 1.8, -1.14), scale=(1.12, 0.62, 1.15), segments=8, rings=4)
    presente(q.quadro((1.16, 1.93, -1.2), rot=(0, 14, 0)), 0.74, 0.66, 0.74, VERDE, OURO, tam_laco=0.4, fundo=True)
    # o braço de -X segurando a corda do saco no ombro
    rolo(q, "Casaco", VERMELHO, [(-0.6, 2.3, 0.02, 0.24), (-0.95, 2.1, -0.06, 0.27), (-1.2, 2.02, -0.3, 0.26), (-1.1, 2.36, -0.68, 0.22)], 8)
    pelo(q, "Pele", NEVE, 0.2, 0.12, pos=(-1.1, 2.37, -0.69), rot=(-42, 0, -6), tufos=5)
    q.sphere("Bota", PRETO, 0.25, pos=(-1.05, 2.58, -0.84), scale=(1.05, 1.0, 0.95), segments=8, rings=5)
    q.sphere("Bota", PRETO, 0.1, pos=(-0.84, 2.66, -0.95), scale=(1.5, 1, 1), segments=6, rings=4)
    saco(q)
    return m


def cabeca(q):
    """A cabeça do Ladrão Noel: a máscara de ladrão, os olhos, o nariz, a barba, o cabelo escapando e o gorro. O ícone `noel` é só ela."""
    c, h = CABECA
    q.torno("Pescoco", PELE, [(h[0] * math.cos(math.radians(a)), h[1] * math.sin(math.radians(a))) for a in (-64, -42, -20, 2, 24, 46)], pos=c,
            scale=(1, 1, h[2] / h[0]), seg=16, topo=False)
    for s in (-1, 1):
        q.sphere("Pescoco", PELE, 0.2, pos=(0.99 * s, 3.2, 0.0), scale=(0.7, 1.1, 0.85), segments=6, rings=4)
    mascara(q, "Mascara", PRETO, c, h, False, lambda a: -15 + 14 * math.exp(-(a / 11) ** 2) + 15 * (abs(a) / 100) ** 2,
            lambda a: 24 - 4 * math.exp(-(a / 9) ** 2) - 9 * (abs(a) / 100) ** 2, n=16, grossa=0.05, largura=100)
    for s in (-1, 1):
        olho(q, c, h, 21 * s, 4, 0.2, olhar=(-0.14 * s, 0.0), saltado=0.12)
    q.sphere("Nariz", ROSADO, 0.18, pos=(0, 3.17, -1.03), scale=(1.12, 0.95, 1), segments=9, rings=5)
    barba(q)
    # o cabelo castanho escapando do gorro (a barba é de mentira!)
    n = 22
    linhas = []
    for base, fora in ((-2, -0.03), (3, 0.075), (26, 0.09)):
        linha = []
        for i in range(n + 1):
            lon = 290 - 220 * i / n
            franja = 9 * abs(math.sin(math.pi * i / 4 + math.pi / 4)) ** 0.6 if base < 20 else 0
            curto = 16 * max(abs(lon - 180) / 110 - 0.55, 0) if base < 20 else 0
            linha.append(casca(c, h, lon, base - franja + curto, fora if 0 < i < n else -0.03))
        linhas.append(linha)
    q.m.macio(p for linha in linhas for p in linha)
    q.grade("Cabelo", CABELO, linhas)
    # o gorro vermelho caindo para +X, com a barra de pelo e o pompom
    g = q.quadro((0, 3.82, 0.03), rot=(-8, 0, -4))
    pelo(g, "Pele", NEVE, 0.86, 0.19, tufos=10)
    gorro_mole(g, "Casaco", VERMELHO, [(0, 0.05, 0, 0.88), (0, 0.4, 0.03, 0.79), (0.05, 0.75, 0.08, 0.6), (0.2, 1.05, 0.12, 0.4), (0.48, 1.18, 0.14, 0.26), (0.78, 1.06, 0.12, 0.18),
                                       (0.98, 0.78, 0.09, 0.13)], seg=12, topo=False)
    g.sphere("Pele", NEVE, 0.26, pos=(1.04, 0.64, 0.08), segments=9, rings=6)


def barba(q):
    """A barba branca de gomos redondos, o bigode de duas pontas e o sorriso aberto."""
    c, h = (0, 2.96, -0.24), (0.9, 0.66, 0.74)
    n = 24
    linhas = []
    for t in range(5):
        linha = []
        for i in range(n + 1):
            lon = 112 - 224 * i / n
            gomo = abs(math.cos(math.pi * i / 4)) ** 0.5
            ponta = min((112 - abs(lon)) / 28, 1) ** 0.6  # as costeletas, que afinam até sumir
            meio = math.cos(math.radians(lon) * 0.62)
            cima = 32 - 18 * math.exp(-(lon / 34) ** 2)
            baixo = 26 + (-78 - 14 * gomo) * ponta
            fora = (-0.12, 0.08, 0.15, 0.12, -0.08)[t] * (0.5 + 0.5 * meio) + 0.1 * (gomo - 0.5) * (t in (1, 2))
            fora = fora * ponta - 0.08 * (1 - ponta)
            linha.append(casca(c, h, lon, baixo + (cima - baixo) * (0, 0.08, 0.34, 0.78, 1)[t], fora))
        linhas.append(linha)
    q.m.macio(tuple(q.t @ Vector(p)) for linha in linhas for p in linha)
    q.grade("Pele", NEVE, linhas)
    b = q.quadro((0, 2.87, -1.085), rot=(-4, 180, 0))
    b.forma("Boca", BOCA, k.shape_placa, contorno=[(-0.31, 0.12), (-0.28, -0.06), (-0.15, -0.21), (0, -0.25), (0.15, -0.21), (0.28, -0.06), (0.31, 0.12)], fundo=0.05,
            costas=False)
    b.grade("Olho", BRANCO, [[(-0.23, -0.02, 0.065), (0.23, -0.02, 0.065)], [(-0.27, 0.12, 0.065), (0.27, 0.12, 0.065)]])
    for s in (-1, 1):
        pts = [(-0.04, 3.07, -1.12, 0.09), (0.2, 3.04, -1.15, 0.13), (0.42, 3.03, -1.06, 0.12), (0.6, 3.12, -0.93, 0.08), (0.7, 3.26, -0.84, 0.005)]
        rolo(q, "Pele", NEVE, [(s * x, y, z, r) for x, y, z, r in pts], 6, macio=True)


def saco(q):
    """O saco de presentes nas costas, puxado para -X para aparecer de frente, com o $ de ladrão, a corda até a mão e os presentes saindo."""
    s = q.quadro((-0.62, 0.72, 1.28), rot=(-6, 0, 7))
    s.torno("Saco", SACO, [(0.45, 0.0), (0.8, 0.12), (1.0, 0.45), (1.05, 0.92), (0.9, 1.48), (0.68, 1.99)], seg=14, topo=False)
    s.torno("Saco2", SACO2, [(0.64, 2.02), (0.0, 1.95)], seg=10)
    pelo(s, "Saco", SACO, 0.66, 0.13, pos=(0, 2.06, 0), tufos=7)
    s.torus("Corda", CABELO, 0.72, 0.07, pos=(0, 1.84, 0), segments=12, tube_segments=3)
    cifrao(s.quadro((0.0, 0.85, 1.03), rot=(0, 180, 0)), "Cifrao", VERDE, 1.05, lambda x, y: 1.15 - math.sqrt(1.15 ** 2 - x * x - y * y))
    presente(s.quadro((-0.26, 1.86, -0.12), rot=(8, 25, 12)), 0.62, 0.66, 0.62, AZUL, OURO, tam_laco=0.32, so_tampa=True)
    presente(s.quadro((0.27, 1.8, 0.2), rot=(-8, -15, -14)), 0.55, 0.62, 0.55, VERMELHO, NEVE, tam_laco=0.3, so_tampa=True)
    b = s.quadro((-0.34, 1.75, 0.36), rot=(-6, 60, 10))
    for parte, cor in ((0, VERMELHO), (1, NEVE)):
        b.forma("Bengala", cor, shape_listras, pts=caminho_bengala(1.15, 0.2, 2, arco=4), raio=0.09, lados=4, por_listra=1, parte=parte, giros=0.7)
    rolo(q, "Corda", CABELO, [(-0.95, 2.6, 0.75, 0.075), (-1.0, 2.7, 0.2, 0.075), (-1.05, 2.6, -0.75, 0.075)], 5)


def build():
    return [arvore(), varal(), bengala(), boneco(), ladrao(), gorro()]


if __name__ == "__main__":
    lp.run(build)
