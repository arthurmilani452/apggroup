"""O Ladrão Noel vivo (Config.NoelLook): de perto, ele entra no lugar da estátua dele (LadraoNoel, do Natal.py) no pé da árvore da praça, e é quem dá o presente do dia.

  NoeLadrao   o ladrão do jogo disfarçado de Papai Noel, a mesma pessoa da estátua, agora com juntas: a máscara preta, o cabelo castanho escapando do gorro, a barba
              branca de mentira (o elástico atrás da orelha), a barriga, o saco de juta com o cifrão e os presentes saindo, e o presente que ele estende

O corpo é o do povo da rua (PedCorpo, com as cores da pessoa: leia o cabeçalho do Pedestres.py) e o que está aqui é só dele; o rótulo diz o membro. Aqui tudo é desenhado no
tamanho dele na praça (SIZE), nos mesmos lugares e com as mesmas cores da estátua, e no fim a conta volta para o boneco padrão. Ele inteiro, com o corpo, não pesa mais que ela.
O casaco, o cinto e os presentes que saem do saco vão com o tronco; o saco, a corda e quem mora nele vão com o quadril. Assim o saco pula sozinho: o quadril vira para um lado,
o tronco desvira para o outro, e só ele sai do lugar (o hop do Shared/NoelClips.luau).
A pupila é um furo no branco do olho, por onde aparece a máscara: é uma peça a menos, e ela pisca junto.
Os que só aparecem num momento (Props da ficha) nascem invisíveis: a barba caída no elástico (HeadBarbaCaida, que traz os olhos arregalados: quando ela aparece, ele acabou
de levar o susto), o olho fechado (HeadPisca: o risco dele é a fresta por onde aparece o preto de baixo), o presente da mão (HandRPresente e HandRFita), o calombo que alguém
faz no saco por dentro (HipCalombo) e os olhos dessa pessoa, que tem orelha redonda e mora na boca do saco (HipBicho).

Rodar: python3 avenida/art/blender/build_all.py LadraoNoel      (as fotos com as poses: avenida/tools/preview/ladroes.py --turma=noel)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from AtendentesBalcao import held  # noqa: E402
from Ladroes import UP, Medida, Softer, curve, dome, hem, mask, on_head  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from LojinhasKit import shape_traco  # noqa: E402
from Natal import (AZUL, BOCA, BRANCO, BRILHO, CABELO, NEVE, OURO, PELE, PRETO, ROSADO, SACO, SACO2, VERDE, VERMELHO, Quadro, caminho_bengala, casca,  # noqa: E402
                   gorro_mole, no_perfil, shape_caixinha, shape_listras)
from Pedestres import HEAD_Y, add_open, face, oval, patch  # noqa: E402
from Pedreiro import weave  # noqa: E402
from Policiais import near  # noqa: E402

NOEL_TRIS, NOEL_PARTS = 2032, 26  # o que é só dele, com o saco e o presente: com o corpo, menos que a estátua (o test_noel.py faz a conta)
SIZE = (0.665, 1.16, 1.32)  # altura, largura e cabeça: as do Config.NoelLook (o test_noel.py confere)
NECK = 3.4  # a junta do pescoço no boneco padrão


class Noel(Medida):
    """O tamanho dele (a Medida dos ladrões)."""

    def __init__(self):
        self.tall, self.wide, self.head = SIZE

    def crown(self):
        """O quadro da cabeça: o que se desenha nele em studs da praça sai no tamanho do crânio padrão, que é como a cabeça vai no arquivo."""
        return lp.place((0, NECK, 0)) @ Matrix.Scale(1 / self.head, 4) @ lp.place((0, -NECK * self.tall, 0))


class Ladrao(Softer):
    """A pessoa com a sombra macia dos ladrões, no peso dele."""

    def __init__(self):
        super().__init__("NoeLadrao")
        self.limit = NOEL_TRIS
        self.rounded = ("HeadPele", "HeadBarba", "HeadBarbaCaida", "TorsoPele", "ForeRPele", "ForeLPele", "FootRBota", "FootLBota", "HeadCabelo", "HipSaco")


class Lugar(Quadro):
    """O Quadro do Natal.py, com cada peça no membro dela."""

    def quadro(self, pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
        return Lugar(self.m, self.t @ lp.place(pos, rot, scale))

    def forma(self, label, color, shape, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, material="", **kw):
        bm = lp.bmesh.new()
        shape(bm, **kw)
        lp.bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        lp.bmesh.ops.transform(bm, matrix=self.t @ lp.place(pos, rot, scale), verts=bm.verts)
        mesh = lp.bpy.data.meshes.new("tmp")
        bm.to_mesh(mesh)
        bm.free()
        self.m.join(label, color, material, mesh)


def smooth(k):
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)


def weight(m):
    """Os triângulos e as peças só dele."""
    rows = [g for g in m.groups.values() if not g.get("exact")]
    return sum(len(f.verts) - 2 for g in rows for f in g["bm"].faces), len(rows)


# ---------------------------------------------------------------------------
# o que se repete
# ---------------------------------------------------------------------------

PUFF = ((-0.45, -0.85), (0.72, -0.5), (0.72, 0.5), (-0.45, 0.85))  # o corte do pelo: { para fora, para cima }, em partes da grossura; aberto do lado do pano
RIDGE = ((-0.45, -0.8), (0.8, 0.0), (-0.45, 0.8))  # o mesmo, mais leve


def fur(m, label, where, radius, tube, cols, squash=1.0, arc=None, color=NEVE, puff=0.16, cut=PUFF):
    """O pelo branco da roupa: um pneuzinho de tufos em volta do eixo Y do quadro `where`. arc = só este pedaço da volta (graus a partir da frente)."""
    n = cols + 1 if arc else cols
    path = []
    for k in range(n):
        a = math.radians(arc[0] + (arc[1] - arc[0]) * k / cols if arc else 360 * k / cols)
        thick = tube * (1 - puff * (k % 2))
        out = Vector((math.sin(a), 0, -math.cos(a) * squash))
        turn = where.to_3x3()
        path.append((where @ (out * radius), turn @ out * thick, turn @ UP * thick))
    hem(m, label, color, path, cut, closed=not arc, middle=tuple(where @ Vector((0, 0, 0))))


def bell(m, label, color, where, profile, cols, squash=1.0):
    """Um torno aberto nas duas pontas: perfil [(raio, altura)] de baixo para cima."""
    ring = [2 * math.pi * k / cols for k in range(cols)]
    mid = (profile[0][1] + profile[-1][1]) / 2
    add_open(m, label, color, lambda bm: weave(bm, [[where @ Vector((r * math.sin(a), y, -r * squash * math.cos(a))) for a in ring] for r, y in profile], True),
             middle=tuple(where @ Vector((0, mid, 0))))


def roll(m, label, color, points, sides, flip=False):
    """Um rolinho de grossura variável por [(x, y, z, raio)], aberto nas pontas (o bigode, a alça do saco). flip = o mesmo, espelhado para o outro lado do corpo."""
    spots = [Vector(p[:3]) for p in points]
    rows, u = [], None
    for i, p in enumerate(spots):
        go = (spots[min(i + 1, len(spots) - 1)] - spots[max(i - 1, 0)]).normalized()
        u = go.cross(UP) if u is None else u - go * u.dot(go)
        u.normalize()
        v = go.cross(u)
        rows.append([p + (u * math.cos(a) + v * math.sin(a)) * points[i][3] for a in (2 * math.pi * k / sides for k in range(sides))])
    if flip:
        rows = [[Vector((-p.x, p.y, p.z)) for p in row[::-1]] for row in rows]
        spots = [Vector((-p.x, p.y, p.z)) for p in spots]
    # (o rolo é aberto e comprido: "para fora" é para longe da linha do meio dele, e não de um ponto só)
    bm = lp.bmesh.new()
    weave(bm, rows, True)
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    f = bm.faces[0]
    if f.normal.dot(f.calc_center_median() - (spots[0] + spots[1]) / 2) < 0:
        lp.bmesh.ops.reverse_faces(bm, faces=bm.faces)
    mesh = lp.bpy.data.meshes.new("tmp")
    bm.to_mesh(mesh)
    bm.free()
    m.join(label, color, "", mesh)


def bow(q, label, color, size, sides=5, knot=True):
    """O laço gordinho: as duas alças de gota e o nó."""
    for s in (-1, 1):
        q.torno(label, color, [(r * size, y * size) for r, y in ((0.0, 0.0), (0.22, 0.32), (0.31, 0.74), (0, 1.0))], rot=(0, 0, -s * 64), scale=(1, 1, 0.66), seg=sides)
    if knot:
        q.torno(label, color, [(0.0, -0.12 * size), (0.2 * size, 0.04 * size), (0, 0.24 * size)], seg=sides)


def gift(q, size, color, ribbon, labels, low=0.0, bottom=False, tie=0.4, sides=5, knot=True):
    """O presente em pé na origem do quadro: a caixa de canto redondo, a tampa, a fita em cruz e o laço. low = quanto do pé dele está enterrado no saco (partes da altura)."""
    (w, h, d), (box, band) = size, labels
    small, corner = min(w, d), 0.13 * min(w, d)
    lid, lip, y0 = 0.3 * h, 0.035 * small, low * h
    if low < 0.7:
        q.forma(box, color, shape_caixinha, w=w - 2 * lip, h=h - lid - y0, d=d - 2 * lip, canto=corner, y0=y0, fundo=bottom, topo=False, chanfro=False)
    y1 = max(y0, h - lid)
    q.forma(box, color, shape_caixinha, w=w, h=h - y1, d=d, canto=corner, y0=y1)
    e, half = 0.02 * small, 0.125 * small
    for turn, far in ((0, d / 2), (90, w / 2)):
        side = [(-far + lip - e, y0), (-far + lip - e, h - lid)] if low < 0.7 else []
        side += [(-far - e, y1), (-far - e, h - corner), (-far + corner * 0.8, h + e)]
        path = side + [(-z, y) for z, y in side[::-1]]
        q.forma(band, ribbon, lambda bm, path=path: weave(bm, [[Vector((s * half, y, z)) for s in (1, -1)] for z, y in path]), rot=(0, turn, 0))
    if tie:
        bow(q.quadro((0, h + 0.03 * small, 0), rot=(0, 20, 0)), band, ribbon, tie, sides, knot)


# ---------------------------------------------------------------------------
# a cabeça
# ---------------------------------------------------------------------------

EYE = (0.265, 0.052, 0.162, 0.196)  # o meio do olho, meia largura e meia altura (no crânio padrão)
LIFT = 0.15  # quanto o olho salta
PUPIL = (0.024, 0.0, 0.094, 0.116)  # para dentro, para baixo, meia largura e meia altura do furo
BEARD = ((0, 2.96, -0.24), (0.9, 0.66, 0.74))  # o ovo em que a barba assenta, o mesmo da estátua


def eyes(m):
    """O branco dos olhos, com o furo da pupila e o brilho dentro dele. Devolve a superfície de cada um."""
    x, y, w, h = EYE
    out = {}
    for s in (-1, 1):
        on = out[s] = dome(s * x, y, w, h, LIFT)
        px, py = s * (x - PUPIL[0]), y - PUPIL[1]
        n = 10
        rows = []
        for k, up in ((1.0, None), (0.55, 0.004), (0.0, 0.0)):  # da beirada para o furo
            row = []
            for i in range(n):
                a = 2 * math.pi * (i + 0.5) / n
                rim, hole = (s * x + w * math.cos(a), y + h * math.sin(a)), (px + PUPIL[2] * math.cos(a), py + PUPIL[3] * math.sin(a))
                p = [hole[j] + (rim[j] - hole[j]) * k for j in range(2)]
                row.append(face(*p, 0.045) if up is None else on(*p, up))
            rows.append(row)
        add_open(m, "HeadOlho", BRANCO, lambda bm, rows=rows: weave(bm, rows, True), middle=tuple(on(s * x, y, -0.4)))
        patch(m, "HeadOlho", BRANCO, oval(px - 0.034, py + 0.04, 0.036, 0.042, 5), 0.03, where=on, rings=1, edge=0.016, middle=tuple(on(s * x, y, -0.4)))
    return out


def lids(m, on):
    """O olho fechado rindo: a pálpebra em dois pedaços, com a fresta em arco por onde aparece o preto do furo da pupila."""
    x, y, w, h = EYE
    for s in (-1, 1):
        mid = s * (x - PUPIL[0])

        def at(u, v, g, s=s, on=on):
            return on[s](s * x + w * 1.12 * u, y + h * 1.14 * v, g)
        cols = []
        for u in (-0.98, -0.5, 0.0, 0.5, 0.98):
            t = (s * x + w * 1.12 * u - mid) / (PUPIL[2] * 0.92)  # onde está na fresta: -1 a 1
            tall, open_ = math.sqrt(1 - u * u), max(0.0, 1 - t * t) ** 0.5
            line = -0.08 - 0.19 * min(1.0, t * t)
            cols.append((at(u, tall, 0.03), at(u, line + (tall - line) * 0.55, 0.085), at(u, line + 0.1 * open_, 0.075), at(u, line - 0.1 * open_, 0.075), at(u, -tall, 0.03)))
        for a, b in ((0, 3), (3, 5)):
            add_open(m, "HeadPisca", near(PELE), lambda bm, a=a, b=b, cols=cols: (weave(bm, [c[a:b] for c in cols]), lp.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-3)),
                     middle=tuple(on[s](s * x, y, -0.4)))


def whiskers(m, q, label, color, wide, n, sides, where=lambda p: p):
    """A barba: os gomos em volta da boca e o bigode de duas pontas. where = para onde vai cada ponto dela (a caída é a mesma, pendurada)."""
    c, h = BEARD
    rows = [[], [], [], []]
    for i in range(n + 1):
        lon = wide * (2 * i / n - 1)
        a, long = abs(lon), 1.0 if i % 3 else 0.0  # dois compridos e um curto: o gomo sai redondo
        thin = min((112 - a) / 26, 1) ** 0.6  # as costeletas, que afinam até sumir
        top = curve([(0, -34), (7.5, -34), (22.4, -9), (37.4, 13), (52.3, 24), (112, 31)], a)
        low = 26 - (72 + 18 * long) * thin
        for row, k, out in zip(rows, (0.0, 0.24, 0.66, 1.0), (-0.1, 0.07, 0.13, 0.03)):
            row.append(q.t @ where(Vector(casca(c, h, lon, top + (low - top) * k, (out + (0.04 * long if out > 0 else 0)) * thin - 0.06 * (1 - thin)))))
    add_open(m, label, color, lambda bm: weave(bm, rows), middle=tuple(q.t @ where(Vector((0, 2.9, -0.2)))))
    for flip in (False, True):
        roll(m, label, color, [(*(q.t @ where(Vector(p[:3]))), p[3] / SIZE[2]) for p in ((-0.02, 3.08, -1.04, 0.12), (0.22, 3.03, -1.05, 0.14), (0.5, 3.05, -0.94, 0.11), (0.78, 3.2, -0.72, 0.005))], sides, flip)


def beard(m, q):
    """A barba de mentira no lugar, com o elástico, que passa por cima da orelha."""
    white = near(NEVE, 1)
    whiskers(m, q, "HeadBarba", white, 112, 15, 5)
    for s in (-1, 1):
        tie(m, q, "HeadBarba", white, [(s * x, y, z) for x, y, z in ((0.93, 3.25, -0.26), (1.02, 3.44, -0.1), (1.06, 3.47, 0.06), (1.03, 3.32, 0.2), (0.96, 3.08, 0.22))])


def tie(m, q, label, color, path, half=0.02):
    """O elástico: uma fitinha rente à cabeça."""
    spots, mid = [Vector(p) for p in path], Vector((0, 3.0, 0.1))
    rows = []
    for i, p in enumerate(spots):
        go = (spots[min(i + 1, len(spots) - 1)] - spots[max(i - 1, 0)]).normalized()
        side = go.cross(p - mid).normalized() * half
        rows.append([q.t @ (p - side), q.t @ (p + side)])
    add_open(m, label, color, lambda bm: weave(bm, rows), middle=tuple(q.t @ mid))


def fallen(m, q):
    """A barba caída: a mesma, pendurada no elástico em cima da pança, com o buraco da boca à mostra. Os olhos arregalados vêm nela."""
    white = near(NEVE, 2)
    whiskers(m, q, "HeadBarbaCaida", white, 82, 12, 4, lambda p: Vector((p.x * 0.96, 2.36 + (p.y - 3.05) * 0.84, p.z * 0.84 - 0.36)))
    for s in (-1, 1):
        tie(m, q, "HeadBarbaCaida", white, [(s * x, y, z) for x, y, z in ((0.74, 2.36, -0.56), (0.98, 2.92, -0.26), (1.06, 3.38, 0.05), (0.98, 3.12, 0.24))])
    x, y, w, h = EYE
    for s in (-1, 1):
        on, n = dome(s * x, y, w, h, LIFT), 10
        px = s * (x - PUPIL[0])
        ring = [2 * math.pi * (i + 0.5) / n for i in range(n)]
        wide = [[face(s * x + w * 1.3 * math.cos(a), y + 0.01 + h * 1.28 * math.sin(a), 0.06) for a in ring], [on(px + PUPIL[2] * 1.3 * math.cos(a), y + PUPIL[3] * 1.3 * math.sin(a), 0.012) for a in ring]]
        add_open(m, "HeadBarbaCaida", white, lambda bm, wide=wide: weave(bm, wide, True), middle=tuple(on(s * x, y, -0.4)))


def stubble(m):
    """A barba por fazer de verdade, que a de mentira tapa: uns risquinhos em volta da boca."""
    spots = ((0.0, -0.585, 0), (0.13, -0.575, 12), (0.25, -0.53, 28), (0.33, -0.43, 40), (0.4, -0.55, 40), (0.45, -0.33, 20), (0.53, -0.45, 24), (0.15, -0.215, -14), (0.31, -0.235, -24))
    for x, y, tilt in spots:
        for s in (-1, 1) if x else (1,):
            c, d = math.cos(math.radians(tilt * s)), math.sin(math.radians(tilt * s))
            line = [face(s * x + a * c - b * d, y + a * d + b * c, 0.016) for a, b in ((-0.014, 0.03), (-0.014, -0.036), (0.014, -0.036), (0.014, 0.03))]
            add_open(m, "HeadCabelo", CABELO, lambda bm, line=line: bm.faces.new([bm.verts.new(p) for p in line]), middle=(0, HEAD_Y, 0))


def head(m, who):
    q = Lugar(m, who.crown())
    # a máscara, os olhos e o narigão
    mask(m, "HeadMascara", PRETO, [(0, 0.24), (14, 0.275), (40, 0.27), (90, 0.19)], [(0, -0.02), (13, -0.14), (28, -0.165), (60, -0.11), (90, -0.03)], 0.05, 12, sides=(-86, 86))
    on = eyes(m)
    lids(m, on)
    nose = face(0, -0.115)

    def ball(bm):  # só a frente dela: o resto fica dentro da cara
        lp.shape_sphere(bm, 0.152, segments=8, rings=4, scale=(1.14, 0.97, 1.0))
        lp.bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > 0.07], context="FACES")
        lp.bmesh.ops.translate(bm, verts=bm.verts, vec=(0, nose.y, nose.z - 0.085))
    add_open(m, "HeadNariz", ROSADO, ball, middle=(0, nose.y, nose.z))
    # o sorriso, com os dentes: fica no rosto, e a barba dá a volta nele
    patch(m, "HeadBoca", BOCA, [(-0.245, -0.25), (-0.225, -0.39), (-0.13, -0.5), (0, -0.53), (0.13, -0.5), (0.225, -0.39), (0.245, -0.25)], 0.035, rings=1, edge=0.0)
    patch(m, "HeadPele", NEVE, [(-0.215, -0.25), (-0.185, -0.355), (0, -0.375), (0.185, -0.355), (0.215, -0.25)], 0.05, rings=1, edge=0.03)
    stubble(m)
    beard(m, q)
    fallen(m, q)

    # o cabelo castanho escapando do gorro, em mechas (a linha de cima fica debaixo do pelo do gorro, que é torto)
    cols = 12

    def hair(bm):
        rows = [[], [], []]
        for k in range(cols + 1):
            t = 66 + 228 * k / cols
            a, end = math.radians(t), k in (0, cols)
            brim = (3.84 - 0.129 * math.cos(a) - 0.065 * math.sin(a) - NECK * who.tall) / who.head - HEAD_Y + NECK
            low = 0.1 - 0.17 * smooth((abs(t - 180) - 114) / -54) + (-0.055 if k % 2 else 0.045)
            for row, y, g in zip(rows, (brim, low, low - 0.07), (0.05, 0.075, -0.03)):
                row.append(on_head(t, y, -0.02 if end else g))
        weave(bm, rows)
    add_open(m, "HeadCabelo", CABELO, hair, middle=(0, HEAD_Y, 0))
    # o gorro vermelho caindo para +X, com a barra de pelo e o pompom
    g = q.quadro((0, 3.82, 0.03), rot=(-8, 0, -4))
    fur(m, "HeadPele", g.t, 0.89, 0.2, 14)
    g.m.macio = lambda points: None  # (a sombra macia daqui é a do Softer)
    gorro_mole(g, "HeadGorro", VERMELHO, [(0, 0.12, 0, 0.985), (0, 0.4, 0.03, 0.87), (0.05, 0.75, 0.08, 0.63), (0.2, 1.05, 0.12, 0.42), (0.48, 1.18, 0.14, 0.26), (0.78, 1.06, 0.12, 0.18), (0.98, 0.78, 0.09, 0.13)],
               seg=9, topo=False)
    g.sphere("HeadPele", NEVE, 0.265, pos=(1.04, 0.64, 0.08), segments=6, rings=4)


# ---------------------------------------------------------------------------
# o corpo
# ---------------------------------------------------------------------------

FLAT = 0.92  # o casaco é um pouco achatado, como o da estátua
COAT = [(1.06, 1.0), (1.14, 1.5), (1.03, 1.95), (0.83, 2.3), (0.5, 2.6)]  # (raio, altura)


def wide_at(y):
    """O raio do casaco na altura y."""
    for (r0, y0), (r1, y1) in zip(COAT, COAT[1:]):
        if y <= y1:
            return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
    return COAT[-1][0]


def coat(m):
    here = lp.place()
    bell(m, "TorsoCasaco", VERMELHO, here, COAT, 12, FLAT)
    fur(m, "TorsoPele", lp.place((0, 0.98, 0)), 1.03, 0.19, 12, FLAT)
    fur(m, "TorsoPele", lp.place((0, 2.5, 0)), 0.58, 0.2, 7, FLAT, arc=(50, 310), cut=RIDGE)
    for ys in ((1.08, 1.4), (1.72, 1.95, 2.3, 2.5)):  # a tira branca da frente, em cima e embaixo do cinto
        rows = [[Vector((x, y, -FLAT * math.sqrt((wide_at(y) + g) ** 2 - x * x))) for x, g in ((0.17, -0.03), (0.12, 0.055), (-0.12, 0.055), (-0.17, -0.03))] for y in ys]
        add_open(m, "TorsoPele", NEVE, lambda bm, rows=rows: weave(bm, rows), middle=(0, sum(ys) / len(ys), 0))
    # o cinto com a fivela
    bell(m, "TorsoCinto", PRETO, here, [(1.2, 1.385), (1.19, 1.71), (1.06, 1.75)], 12, FLAT)
    m.loop("TorsoOuro", OURO, [(x, y, -1.11) for x, y in ((0.27, 1.37), (0.27, 1.75), (-0.27, 1.75), (-0.27, 1.37))], 0.07, normal=(0, 0, -1), segments=3)
    m.box("TorsoOuro", OURO, (0.25, 0.085, 0.07), (0.13, 1.56, -1.12))


BOOT = [(0.0, 0.37, 0.58, 0.34), (0.13, 0.41, 0.63, 0.37), (0.32, 0.37, 0.5, 0.35), (0.5, 0.31, 0.33, 0.32)]  # { altura, meia largura, para a frente, para trás }
BOOT_TOP = 0.66  # o cano fecha em volta da canela do corpo, que é da mesma cor: aberto, a perna que se inclina no aceno deixava a borda dele de fora, em dentes


def limbs(m, who):
    """O pelo dos punhos e as botas (o branco que sai do cano delas é a coxa do corpo, que tem a cor do pelo)."""
    for s, side in ((1, "R"), (-1, "L")):
        fur(m, f"Fore{side}Pele", lp.place(tuple(who.at(s * 0.965, 2.02, 0))), 0.17, 0.15, 8, cut=RIDGE)
        ring = [2 * math.pi * (k + 0.5) / 8 for k in range(8)]
        rows = [[Vector((s * 0.455 + w * math.sin(a), y, -(ahead if math.cos(a) > 0 else behind) * math.cos(a) + 0.02)) for a in ring] for y, w, ahead, behind in BOOT]

        def boot(bm, rows=rows, top=(s * 0.455, BOOT_TOP, 0.02)):
            weave(bm, rows, True)
            bm.verts.ensure_lookup_table()
            last, tip = bm.verts[-8:], bm.verts.new(top)
            for k in range(8):
                bm.faces.new((last[k], last[(k + 1) % 8], tip))
        add_open(m, f"Foot{side}Bota", PRETO, boot, middle=(s * 0.455, 0.36, 0))


# ---------------------------------------------------------------------------
# o saco e o presente
# ---------------------------------------------------------------------------

BAG = [(0, 0), (0.82, 0.14), (1.05, 0.72), (0.93, 1.42), (0.68, 1.95), (0.8, 2.08), (0.6, 2.17)]
# o $ do cifrao do Natal.py, no mesmo tamanho: o S e o risco, com pontos em cima das quinas do saco (o gomo em x = -0,14 e a barriga em y = -0,13)
MONEY = (([(0.28, 0.24), (0.1, 0.36), (-0.14, 0.35), (-0.28, 0.2), (-0.14, 0.04), (0.18, -0.05), (0.28, -0.17), (0.14, -0.35), (-0.14, -0.35), (-0.28, -0.24)], 0.168),
         ([(0, -0.52), (0, -0.13), (0, 0.52)], 0.116))


def money(s):
    """O cifrão pintado no saco. A fita não tem beirada, então cada ponto deita no pano: solta dele, de lado ela aparecia voando."""
    side = [(-math.sin(a), math.cos(a)) for a in (2 * math.pi * i / 11 for i in range(6, 11))]  # as quinas de trás, da direita dele para a esquerda

    def shape(bm):
        for line, wide in MONEY:
            shape_traco(bm, line, False, wide, 0, ponta=2, plano=True)
        for v in bm.verts:
            r = no_perfil(BAG, v.co.y + 0.85)
            v.co.z = r * no_perfil(side, v.co.x / r) + 0.022
    s.forma("HipCifrao", VERDE, shape, (0, 0.85, 0))


def bag(m):
    s = Lugar(m, pos=(-0.62, 0.72, 1.28), rot=(-6, 0, 7))
    s.torno("HipSaco", SACO, BAG, seg=11, topo=False)
    bell(m, "HipCorda", SACO2, s.t, [(0.7, 1.75), (0.8, 1.84), (0.69, 1.93)], 11)
    s.torno("HipCorda", SACO2, [(0.62, 2.06), (0, 2.42)], seg=8)  # o escuro de dentro, cheio até a boca
    money(s)
    # os presentes e a bengala doce, saindo
    gift(s.quadro((-0.24, 1.8, -0.06), rot=(8, 25, 12)), (0.62, 0.68, 0.62), AZUL, OURO, ("TorsoAzul", "TorsoOuro"), low=0.7, tie=0.34, sides=4, knot=False)
    gift(s.quadro((0.27, 1.76, 0.2), rot=(-8, -15, -14)), (0.56, 0.64, 0.56), VERMELHO, NEVE, ("TorsoCasaco", "TorsoPele"), low=0.7, tie=0.0)
    b = s.quadro((-0.36, 1.75, 0.34), rot=(-6, 60, 10))
    for part, color, label in ((0, VERMELHO, "TorsoCasaco"), (1, NEVE, "TorsoPele")):
        b.forma(label, color, shape_listras, pts=caminho_bengala(1.2, 0.2, 2, arco=3), raio=0.09, lados=4, por_listra=1, parte=part, giros=0.7)
    # quem mora no saco: a cabeça escura com as orelhas redondas, na beirada, e os olhos dele, que só abrem num momento
    pet = s.quadro((-0.5, 2.08, -0.4), rot=(0, 0, 6))
    pet.torno("HipCorda", SACO2, [(0.235, 0.0), (0.2, 0.15), (0, 0.25)], seg=7)
    for k in (-1, 1):
        pet.torno("HipCorda", SACO2, [(0.085, 0.0), (0, 0.14)], pos=(k * 0.15, 0.13, 0.02), rot=(0, 0, -k * 28), scale=(1, 1, 0.6), seg=4)
        eye = pet.t @ lp.place((k * 0.09, 0.125, -0.205), (-24, -k * 22, 0))
        add_open(m, "HipBicho", BRILHO, lambda bm, eye=eye: bm.faces.new([bm.verts.new(eye @ Vector((0.066 * math.cos(a), 0.08 * math.sin(a), 0))) for a in (2 * math.pi * i / 6 for i in range(6))]),
                 middle=tuple(pet.t @ Vector((0, 0, 0.2))))
    # o calombo que ele faz por dentro, do lado que se vê da frente
    out = s.t.to_3x3() @ Vector((-0.86, 0.12, -0.5)).normalized()
    turn = UP.rotation_difference(out).to_matrix().to_4x4()
    lump = Lugar(m, lp.place(tuple(s.t @ Vector((-0.78, 1.12, -0.46)))) @ turn)
    lump.torno("HipCalombo", near(SACO, 2), [(0.36, 0.0), (0.27, 0.27), (0, 0.4)], seg=8)
    # a alça: do nó do saco, por cima do ombro, até a mão, com a ponta caindo no peito (ela fica ali quando a mão a larga)
    roll(m, "HipCorda", SACO2, [(-0.86, 2.46, 0.44, 0.07), (-0.98, 2.58, 0.02, 0.07), (-1.04, 2.52, -0.48, 0.07), (-0.99, 2.24, -0.7, 0.06), (-0.89, 1.97, -0.72, 0.085)], 3)


PALM = Vector((0.02, 0.2, -0.2))  # o meio do fundo do presente, no quadro da mão direita


def present(m, who):
    q = Lugar(m, held(who, 1) @ lp.place(tuple(PALM), (0, 14, 0)))
    gift(q, (0.74, 0.66, 0.74), VERDE, OURO, ("HandRPresente", "HandRFita"), bottom=True, tie=0.42)


def ladrao():
    m, who = Ladrao(), Noel()
    head(m, who)
    coat(m)
    limbs(m, who)
    bag(m)
    present(m, who)
    return who.settle(m)


def build(only=None):
    return [ladrao()]


if __name__ == "__main__":
    lp.run(build)
