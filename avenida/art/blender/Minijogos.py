"""Os minijogos da esteira (Shared/TreadmillSets, TreadmillToys e TreadmillMenu): o quadro de escolher e o cenário de cada jogo.

  QuadroJogos     o quadro do lado da esteira: seis botões em relevo e o guaxinim de máscara espiando por cima (o TreadmillPicker monta por rótulo)
  JogoCofre       o corpo do cofre-porco: o cilindro grosso, a moldura de ouro e o pé
  JogoPorta       a porta dele, com a cara do porco e a trilha do ponteiro
  JogoFocinho     o focinho, que é o volante da porta
  JogoTrava       uma das cinco travas em volta da porta
  JogoPonteiro    o ponteiro que gira
  JogoPilar, JogoLente   o pé e o olho dos feixes do LASER!
  JogoBueiro, JogoTampa  o bueiro da CHINELADA! e a tampa dele, com a carinha de guaxinim
  JogoCabecas     os seis bustos que saem do bueiro: os cinco guardas e o caramelo (o rótulo diz qual; o jogo tira o resto)
  JogoCaminhao, JogoGuindaste, JogoSacola   o caminhãozinho, o guindaste e a sacola de dinheiro da PILHA!

Aqui se desenha de frente: x para a direita de quem olha, y para cima e z para perto dele; o FRENTE vira tudo para a frente do Roblox (-Z).
Rodar: python3 avenida/art/blender/build_all.py Minijogos"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

FRENTE = lp.place((0, 0, 0), (0, 180, 0))

NOITE = lp.rgb(24, 30, 62)
OURO = lp.rgb(255, 200, 60)
CREME = lp.rgb(255, 244, 220)


def C(text):
    return lp.rgb(*(int(text[k:k + 2], 16) for k in (0, 2, 4)))


def perfil(pontos, x):
    """O valor em x de uma linha [(x, y)], reto entre um ponto e outro."""
    if x <= pontos[0][0]:
        return pontos[0][1]
    for (a, p), (b, q) in zip(pontos, pontos[1:]):
        if x <= b:
            return p + (q - p) * (x - a) / (b - a)
    return pontos[-1][1]


def por(m, label, color, builder, at=(0, 0, 0), rot=(0, 0, 0), scale=None, fora=None, dentro=None, material="", vira=FRENTE, **kw):
    """Uma forma no lugar dela (visto de frente). fora(v): tira a face que tiver todos os cantos assim (o que fica enterrado); a forma se vira para fora
    ainda inteira, antes do corte."""
    bm = lp.bmesh.new()
    builder(bm, **kw)
    lp.bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    lp.bmesh.ops.transform(bm, matrix=lp.place(at, rot, scale), verts=bm.verts)
    lp.face_out(bm)
    if fora is not None:
        lp.bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(fora(v.co) for v in f.verts)], context="FACES")
    lp.bmesh.ops.transform(bm, matrix=vira, verts=bm.verts)
    mesh = lp.bpy.data.meshes.new("tmp")
    bm.to_mesh(mesh)
    bm.free()
    m.join(label, color, material, mesh)


def folha(m, label, color, linhas, material="", fecha=False, vira=FRENTE, longe=None):
    """Uma superfície aberta: linhas de pontos do mesmo tanto, ligadas em faces e viradas para longe de `longe` (um ponto, ou uma conta que dá a direção de
    cada lugar; padrão: para quem olha)."""
    bm = lp.bmesh.new()
    rows = [[bm.verts.new(p) for p in linha] for linha in linhas]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for k in range(n if fecha else n - 1):
            j = (k + 1) % n
            pts = [a[k], a[j], b[j], b[k]]
            pts = [p for i, p in enumerate(pts) if all((p.co - q.co).length > 1e-5 for q in pts[:i])]
            if len(pts) > 2:
                bm.faces.new(pts)
    lp.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)  # o meio de uma roda é um ponto só: as faces nascem todas do mesmo lado
    bm.normal_update()
    soma = 0.0
    for f in bm.faces:
        c = f.calc_center_median()
        d = Vector((0, 0, 1)) if longe is None else longe(c) if callable(longe) else c - Vector(longe)
        soma += f.calc_area() * f.normal.dot(d)
    if soma < 0:
        lp.bmesh.ops.reverse_faces(bm, faces=bm.faces)
    lp.bmesh.ops.transform(bm, matrix=vira, verts=bm.verts)
    mesh = lp.bpy.data.meshes.new("tmp")
    bm.to_mesh(mesh)
    bm.free()
    m.join(label, color, material, mesh)


def volta(m, label, color, linha, seg=24, at=(0, 0, 0), rot=(90, 0, 0), de=0, ate=360, vira=FRENTE, material="", casca=False):
    """Uma casca de torno sem tampa: linha = [(raio, altura)] em volta do eixo Y girado por rot (padrão: o eixo de quem olha). Fora é o lado de fora da
    linha fechada (o corte de um anel); com casca, o lado de longe do eixo; numa linha de dois pontos, a direita de quem anda nela."""
    onde = lp.place(at, rot)
    fecha = ate - de >= 360
    n = seg if fecha else seg + 1
    rows = []
    for r, h in linha:
        rows.append([onde @ Vector((r * math.sin(math.radians(de + (ate - de) * k / seg)), h, r * math.cos(math.radians(de + (ate - de) * k / seg)))) for k in range(n)])
    if casca:
        lado = 1 if linha[-1][1] > linha[0][1] else -1
    else:
        lado = -1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(linha, linha[1:] + linha[:1])) < -1e-6 else 1
    volta_, trechos = onde.inverted(), list(zip(linha, linha[1:]))

    def longe(c):
        p = volta_ @ c
        r = math.hypot(p.x, p.z)
        (r0, h0), (r1, h1) = min(trechos, key=lambda t: math.dist((r, p.y), ((t[0][0] + t[1][0]) / 2, (t[0][1] + t[1][1]) / 2)))
        out = Vector((p.x / r * (h1 - h0), r0 - r1, p.z / r * (h1 - h0))) if r > 1e-6 else Vector((0, r0 - r1, 0))
        return onde.to_3x3() @ out * lado
    folha(m, label, color, rows, material, fecha, vira, longe)


def cupula(m, label, color, at, rot, r, alto, seg=8, passos=1, scale=(1, 1, 1), vira=FRENTE, material=""):
    """A meia bola do que encosta numa superfície, sem o fundo: a base em `at`, o alto no +Y do giro, em `passos` anéis até o polo."""
    onde = lp.place(at, rot, scale)
    rows = [[onde @ Vector((r * math.cos(a) * math.sin(t), alto * math.sin(a), r * math.cos(a) * math.cos(t))) for t in (2 * math.pi * j / seg for j in range(seg))]
            for a in (math.pi / 2 * k / passos for k in range(passos))]
    folha(m, label, color, [*rows, [onde @ Vector((0, alto, 0))] * seg], material, True, vira, tuple(onde @ Vector((0, -alto, 0))))


def disco(m, label, color, raio, z, seg=24, at=(0, 0), vira=FRENTE, costas=False, material=""):
    """Uma roda chata olhando para quem olha (costas: para trás)."""
    meio = Vector((at[0], at[1], z))
    borda = [meio + Vector((raio * math.sin(2 * math.pi * k / seg), raio * math.cos(2 * math.pi * k / seg), 0)) for k in range(seg)]
    folha(m, label, color, [borda, [meio] * seg], material, True, vira, (lambda c: Vector((0, 0, -1 if costas else 1))))


def encolhe(contorno, d):
    """O contorno d para dentro: cada ponto anda na bissetriz do canto dele."""
    n = len(contorno)
    lado = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(contorno, contorno[1:] + contorno[:1])) > 0 else -1
    out = []
    for k in range(n):
        p = Vector(contorno[k])
        a, b = (p - Vector(contorno[k - 1])).normalized(), (Vector(contorno[(k + 1) % n]) - p).normalized()
        na, nb = Vector((-a.y, a.x)) * lado, Vector((-b.y, b.x)) * lado
        meio = (na + nb).normalized()
        out.append(tuple(p + meio * min(d / max(0.35, meio.dot(na)), 2.2 * d)))
    return out


def relevo(m, label, color, contorno, linhas, onde=None, fora=None, vira=FRENTE):
    """Um contorno de frente em relevo, sem as costas (elas encostam na placa): linhas = [(quanto encolhe, altura)], da beirada até o tampo."""
    bm = lp.bmesh.new()
    rows = [[bm.verts.new((*q, alto)) for q in (encolhe(contorno, d) if d else contorno)] for d, alto in linhas]
    n = len(contorno)
    for a, b in zip(rows, rows[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    tampo = bm.faces.new(rows[-1])
    bm.normal_update()
    if tampo.normal.z < 0:
        lp.bmesh.ops.reverse_faces(bm, faces=bm.faces)
    if onde is not None:
        lp.bmesh.ops.transform(bm, matrix=onde, verts=bm.verts)
    if fora is not None:
        lp.bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(fora(v.co) for v in f.verts)], context="FACES")
    lp.bmesh.ops.transform(bm, matrix=vira, verts=bm.verts)
    mesh = lp.bpy.data.meshes.new("tmp")
    bm.to_mesh(mesh)
    bm.free()
    m.join(label, color, material="", mesh=mesh)


# ------------------------------------------------------------------------------------------------------------------------ o quadro

QUADRO_TRIS = 1800  # o que aparece de uma vez: a placa, uma moldura, os seis botões com o aro da medalha e a coroa (test_minijogos.py)
# as medidas do Config.FX.TreadmillMenu (o teste confere)
W, H, COLS, FILAS, LIFT, R, MEDALHA = 6.0, 4.3, 1.92, 1.9, 0.12, 0.86, 0.82
TILT, ATRAS, POSTE, MASTRO = 17, 0.8, 9.0, 13.2
CORES = {"Hop": (255, 122, 32), "Catch": (226, 146, 58), "Laser": (255, 216, 48), "Safe": (108, 178, 236), "Slap": (255, 78, 96), "Stack": (58, 168, 84)}
ARO = lp.rgb(132, 150, 214)


def casa(n):
    """O meio do botão n (1 a 6), da esquerda para a direita e de cima para baixo."""
    return ((n - 1) % 3 - 1) * COLS, LIFT + (FILAS / 2 if n <= 3 else -FILAS / 2)


def volta_da_placa(sobra=0.0, passos=3):
    a, b = W / 2 + sobra, H / 2 + sobra
    return lp.rounded_outline([(-a, -b), (a, -b), (a, b), (-a, b)], 0.75 + sobra, passos)


def guaxinim(m):
    """Ele espia por cima da placa, com as mãos na beirada: a pelagem e os olhos na peça clara, a máscara e as mãos na da placa."""
    meio, r = Vector((0, H / 2 + 0.02, -0.3)), (0.98, 0.86, 0.62)
    baixo = meio.y + 0.01  # daí para baixo é a placa que se vê

    def cabeca(turn, y, g=0.0):  # um ponto da cabeça na altura y (0 = o meio), virado turn graus da frente
        k = math.sqrt(max(0.0, 1 - (y / r[1]) ** 2))
        a = math.radians(turn)
        return meio + Vector(((r[0] + g) * k * math.sin(a), y + g * y / r[1], (r[2] + g) * k * math.cos(a)))
    por(m, "Claro", CREME, lp.shape_sphere, meio, scale=r, fora=lambda v: v.y < baixo, radius=1.0, segments=10, rings=6)
    for s in (-1, 1):
        por(m, "Claro", CREME, lp.shape_sphere, (s * 0.66, H / 2 + 0.72, -0.34), (0, 0, s * -24), (0.31, 0.35, 0.17), radius=1.0, segments=6, rings=3)
        cupula(m, "Quadro", NOITE, (s * 0.67, H / 2 + 0.735, -0.22), (90, 0, 0), 0.19, 0.09, 6, scale=(1, 1, 1.12))
    # a máscara: a faixa que sobe em cima de cada olho e afina na têmpora
    colunas = [(-74, 0.34, 0.34), (-52, 0.5, 0.18), (-27, 0.62, 0.06), (0, 0.44, 0.06), (27, 0.62, 0.06), (52, 0.5, 0.18), (74, 0.34, 0.34)]
    folha(m, "Quadro", NOITE, [[cabeca(t, low + (top - low) * v, g) for t, top, low in colunas] for v, g in ((0, 0.0), (0.5, 0.065), (1, 0.0))])
    for s in (-1, 1):
        p = cabeca(s * 27, 0.34, 0.045)
        cupula(m, "Claro", CREME, p, (78, s * 24, 0), 0.19, 0.13, 9, scale=(1, 1, 1.16))
        q = p + Vector((s * -0.03, -0.045, 0.075))
        cupula(m, "Quadro", NOITE, q, (84, s * 14, 0), 0.1, 0.09, 7, scale=(1, 1, 1.2))
        # a mão, com três dedos, por cima da moldura: de cada um, a metade que se vê
        for k in (-1, 0, 1):
            onde = lp.place((s * 1.42 + k * 0.15, H / 2 + 0.05 - 0.03 * abs(k), 0.1), (0, 0, k * -10))
            rows = [[onde @ Vector((0.095 * g * math.sin(t), 0.2 * u, 0.15 * g * math.cos(t))) for t in map(math.radians, (-95, -32, 32, 95))] for u, g in ((-1, 0), (-0.55, 0.84), (0.55, 0.84), (1, 0))]
            folha(m, "Quadro", NOITE, rows)


def moldura(m, label, sul):
    """A volta de ouro (sem a face de dentro, que encosta na placa) e o que segura a placa: o poste (Lado) ou o braço com o mastro (Alta)."""
    anel = []
    for x, y in volta_da_placa(0.02):
        d = Vector((x - max(-W / 2 + 0.75, min(W / 2 - 0.75, x)), y - max(-H / 2 + 0.75, min(H / 2 - 0.75, y))))
        d = d.normalized() if d.length > 1e-6 else Vector((0, 1))
        anel.append([Vector((x + d.x * a, y + d.y * a, z)) for a, z in ((-0.17, 0.0), (-0.08, 0.13), (0.05, 0.13), (0.15, 0.0), (0.13, -0.44), (-0.14, -0.44))])
    linhas = [[ponto[k] for ponto in anel] for k in range(6)]
    folha(m, label, OURO, linhas, fecha=True, longe=(0, 0, -0.2))
    t = math.radians(TILT)

    def prumo(y, z):  # um ponto medido no prumo (a placa fica deitada para trás): y para cima, z para trás
        return y * math.cos(t) + z * math.sin(t), -y * math.sin(t) + z * math.cos(t)
    if sul:
        pts = []
        for y in (0.7, 0.35, -POSTE):
            a, b = prumo(y, ATRAS)
            pts.append((0, a, -b))
        a, b = prumo(0.55, 0.36)
        por(m, label, OURO, lp.shape_sweep, points=[(0, a, -b), pts[1], (0, *[(pts[1][k] + (pts[2][k] - pts[1][k]) * 0.1) for k in (1, 2)]), pts[2]], radius=[0.3, 0.27, 0.23, 0.23], segments=6, caps=False)
    else:
        longe = MASTRO
        a, b = prumo(0.2, 0.6)
        por(m, label, OURO, lp.shape_sweep, points=[(1.4, a, -b), (-longe, a, -b)], radius=0.2, segments=6)
        y0, z0 = prumo(0.9, 0.6)
        y1, z1 = prumo(-15.6, 0.6)
        por(m, label, OURO, lp.shape_sweep, points=[(-longe, y0, -z0), (-longe, y1, -z1)], radius=0.27, segments=6, caps=False)


def chapa(m, label, color, contorno, fundo, bisel, at=(0, 0, 0), rot=(0, 0, 0), segments=1):
    """Um contorno de frente, em relevo, com a beirada redonda e sem as costas (elas encostam na placa)."""
    x, y, z = at
    por(m, label, color, lp.shape_slab, (x, y, z + fundo / 2), rot, fora=lambda v: v.z < z + bisel * 0.5, outline=contorno, depth=fundo, plane="XY", bevel=bisel, segments=segments)


# De cada botão, só o que se vê da frente: a meia volta do torno (volta com de e ate) e o relevo sem as costas. A tela pede uns 100 px de cada um.

def botao_cone(m, x, y):
    cor = lp.rgb(*CORES["Hop"])
    at, rot = (x, y - 0.03, 0.24), (24, 0, 0)
    onde = lp.place(at, rot)
    pe = lp.rounded_outline([(-0.5, -0.3), (0.5, -0.3), (0.5, 0.3), (-0.5, 0.3)], 0.14, 1)
    relevo(m, "Hop", cor, pe, [(0, 0), (0.02, 0.1), (0.07, 0.14)], onde @ lp.place((0, -0.55, 0), (-90, 0, 0)), fora=lambda v: v.z < 0.02)
    volta(m, "Hop", cor, [(0.37, -0.42), (0.11, 0.52), (0.0, 0.58)], 6, at, rot, -100, 100, casca=True)
    for a, b in ((-0.24, -0.07), (0.1, 0.25)):
        r0, r1 = perfil([(-0.42, 0.37), (0.52, 0.11)], a), perfil([(-0.42, 0.37), (0.52, 0.11)], b)
        volta(m, "Claro", CREME, [(r0 + 0.022, a), (r1 + 0.022, b)], 6, at, rot, -100, 100, casca=True)


def botao_coxinha(m, x, y):
    cor = lp.rgb(*CORES["Catch"])
    at, rot = (x + 0.02, y - 0.02, 0.16), (10, 0, -12)
    linha = [(0.3, -0.56), (0.49, -0.38), (0.5, -0.12), (0.32, 0.18), (0.13, 0.48), (0.0, 0.64)]
    volta(m, "Catch", cor, linha, 7, at, rot, -104, 104, casca=True)
    # o guardanapo em volta do pé, de beirada em bico
    onde = lp.place(at, rot)
    alto = [-0.16, -0.31, -0.14, -0.33, -0.12, -0.33, -0.14, -0.31, -0.16]
    rows = []
    for v in (0, 0.45, 1):
        row = []
        for k, topo in enumerate(alto):
            a, h = math.radians(-88 + 22 * k), -0.6 + (topo + 0.6) * v
            r = perfil(sorted((q, p) for p, q in linha), h) + 0.055
            row.append(onde @ Vector((r * math.sin(a), h, r * math.cos(a))))
        rows.append(row)
    folha(m, "Claro", CREME, rows)
    # a mordida: o recheio aparecendo do lado do bico
    cupula(m, "Claro", CREME, tuple(onde @ Vector((0.17, 0.27, 0.13))), (58, 46, -20), 0.17, 0.09, 8, scale=(1, 1, 0.8))


def botao_raio(m, x, y):
    ponta = [(-0.1, 0.68), (0.31, 0.68), (0.11, 0.17), (0.41, 0.17), (-0.2, -0.72), (-0.05, -0.1), (-0.37, -0.1)]
    contorno = lp.rounded_outline([(x + a, y + b) for a, b in ponta], [0.07, 0.06, 0, 0.07, 0, 0, 0.07], 1)
    relevo(m, "Laser", lp.rgb(*CORES["Laser"]), contorno, [(0, 0), (0.02, 0.36), (0.085, 0.44)])


def botao_cofre(m, x, y):
    cor = lp.rgb(*CORES["Safe"])
    caixa = lp.rounded_outline([(x - 0.54, y - 0.46), (x + 0.54, y - 0.46), (x + 0.54, y + 0.54), (x - 0.54, y + 0.54)], 0.17, 1)
    relevo(m, "Safe", cor, caixa, [(0, 0), (0.02, 0.33), (0.08, 0.4)])
    porta = lp.rounded_outline([(x - 0.38, y - 0.3), (x + 0.38, y - 0.3), (x + 0.38, y + 0.38), (x - 0.38, y + 0.38)], 0.11, 1)
    relevo(m, "Safe", cor, porta, [(0, 0.4), (0.04, 0.49)])
    for s in (-1, 1):  # os pezinhos
        por(m, "Safe", cor, lp.shape_box, (x + s * 0.32, y - 0.51, 0.16), fora=lambda v: v.y > y - 0.47 or v.z < 0.1, size=(0.2, 0.16, 0.24))
    for k in range(3):  # o volante de três braços
        por(m, "Claro", CREME, lp.shape_box, (x, y + 0.04, 0.54), (0, 0, 60 * k + 30), fora=lambda v: v.z < 0.51, size=(0.52, 0.085, 0.08))
    cupula(m, "Claro", CREME, (x, y + 0.04, 0.52), (90, 0, 0), 0.14, 0.13, 8)


def botao_chinela(m, x, y):
    giro = math.radians(-24)
    meio = [(-0.62, 0.0), (-0.53, 0.17), (-0.28, 0.2), (0.05, 0.21), (0.34, 0.27), (0.54, 0.21), (0.63, 0.0)]  # (ao comprido, meia largura): do calcanhar ao dedo

    def no(a, b, c=0.0):  # a de lado, b ao comprido
        return Vector((x + a * math.cos(giro) - b * math.sin(giro), y + a * math.sin(giro) + b * math.cos(giro), c))
    contorno = [no(w, b).to_2d()[:] for b, w in meio] + [no(-w, b).to_2d()[:] for b, w in reversed(meio) if w > 0]
    relevo(m, "Slap", lp.rgb(*CORES["Slap"]), contorno, [(0, 0), (0.015, 0.23), (0.07, 0.3)])
    for s in (-1, 1):  # as tiras: do pino entre os dedos até os lados
        pts = [no(0.01 * s, 0.36, 0.28), no(s * 0.09, 0.27, 0.42), no(s * 0.2, 0.08, 0.4), no(s * 0.235, -0.1, 0.27)]
        por(m, "Claro", CREME, lp.shape_sweep, points=pts, radius=[0.065, 0.075, 0.07, 0.06], segments=4, caps=False)


def botao_sacola(m, x, y):
    cor = lp.rgb(*CORES["Stack"])
    at, rot = (x, y - 0.06, 0.12), (8, 0, 6)
    corpo = [(0.3, -0.53), (0.52, -0.33), (0.51, -0.02), (0.17, 0.3), (0.3, 0.56), (0.0, 0.5)]
    volta(m, "Stack", cor, corpo, 6, at, rot, -102, 102, casca=True)
    volta(m, "Claro", CREME, [(0.18, 0.26), (0.235, 0.33), (0.2, 0.41)], 6, at, rot, -102, 102, casca=True)
    # o cifrão, assentado na barriga
    onde, r = lp.place(at, rot), lambda h: perfil([(-0.53, 0.3), (-0.33, 0.52), (-0.02, 0.51), (0.3, 0.17)], h)

    def pele(a, h, g):
        k = r(h) * 0.985 + g
        return onde @ Vector((a, h, math.sqrt(max(0.0, k * k - a * a))))
    s = [(0.155, 0.02), (0.06, 0.085), (-0.07, 0.08), (-0.14, 0.005), (-0.09, -0.085), (0.07, -0.145), (0.145, -0.23), (0.07, -0.315), (-0.06, -0.325), (-0.16, -0.255)]
    fita = []
    for k, (a, b) in enumerate(s):
        p, q = s[max(0, k - 1)], s[min(len(s) - 1, k + 1)]
        d = Vector((q[0] - p[0], q[1] - p[1])).normalized() * 0.05
        fita.append([pele(a - d.y, b + d.x, 0.045), pele(a + d.y, b - d.x, 0.045)])
    folha(m, "Claro", CREME, fita)
    for a, b in ((0.06, 0.19), (-0.43, -0.3)):
        folha(m, "Claro", CREME, [[pele(-0.04, b, 0.045), pele(0.04, b, 0.045)], [pele(-0.04, a, 0.045), pele(0.04, a, 0.045)]])


def aro(m, label, medalha):
    """O molde do aro, no lugar do botão 1 (o jogo copia um para cada botão e pinta com a cor da medalha); com a medalha, a moeda de estrela pendurada nele."""
    x, y = casa(1)
    volta(m, label, ARO, [(R * 0.7, -0.02), (R * 0.8, 0.21), (R * 0.9, 0.21), (R, -0.02)], 14, (x, y, 0))
    if medalha:
        cy = y - MEDALHA
        volta(m, label, ARO, [(0.29, 0.1), (0.31, 0.42)], 8, (x, cy, 0), casca=True)
        disco(m, label, ARO, 0.31, 0.42, 8, (x, cy))
        ponta = [Vector((x + d * math.sin(math.radians(36 * k)), cy + d * math.cos(math.radians(36 * k)), 0.425)) for k in range(10) for d in ((0.24,) if k % 2 == 0 else (0.105,))]
        folha(m, label, ARO, [ponta, [Vector((x, cy, 0.54))] * 10], fecha=True)


def coroa(m):
    """A coroa dos seis de ouro, na cabeça do guaxinim."""
    n, at = 10, Vector((0, H / 2 + 0.76, -0.3))
    fora, alto = [], []
    for k in range(n):
        a = 2 * math.pi * k / n
        d = Vector((math.sin(a) * 0.42, 0, math.cos(a) * 0.32))
        fora.append(at + d)
        alto.append(at + d * 1.16 + Vector((0, 0.44 if k % 2 == 0 else 0.2, 0)))
    folha(m, "Coroa", C("FFD24A"), [fora, alto], fecha=True, longe=at)
    folha(m, "Coroa", C("FFD24A"), [[p * 1.0 + (at - p) * 0.06 for p in alto], [p + (at - p) * 0.06 for p in fora]], fecha=True, longe=at + Vector((0, 6, 0)))
    for k in range(0, n, 2):
        por(m, "Coroa", C("FFD24A"), lp.shape_sphere, tuple(alto[k] + Vector((0, 0.03, 0))), radius=0.075, segments=4, rings=2)


def quadro():
    m = lp.Model("QuadroJogos", limit=2200, view=(-0.35, 0.18, -1.4), sharp=lp.ORGANIC_ANGLE)
    m.pivot()
    for label in ("Quadro", "MolduraLado", "MolduraAlta", "Claro", "Hop", "Catch", "Laser", "Safe", "Slap", "Stack", "Aro", "AroMedalha", "Coroa"):
        m.separate(label)
    placa = volta_da_placa(0.0)
    for z, costas in ((0.0, False), (-0.43, True)):  # a frente e as costas; a grossura é da moldura
        folha(m, "Quadro", NOITE, [[Vector((*q, z)) for q in placa], [Vector((0, 0, z))] * len(placa)], fecha=True, longe=lambda c, costas=costas: Vector((0, 0, -1 if costas else 1)))
    guaxinim(m)
    moldura(m, "MolduraLado", True)
    moldura(m, "MolduraAlta", False)
    for n, faz in enumerate((botao_cone, botao_coxinha, botao_raio, botao_cofre, botao_chinela, botao_sacola), 1):
        faz(m, *casa(n))
    aro(m, "Aro", False)
    aro(m, "AroMedalha", True)
    coroa(m)
    return m


# ------------------------------------------------------------------------------------------------------------------------ as formas dos jogos

RETO = Matrix.Identity(4)
ACO, ACO2, MARINHO = C("C8D2E8"), C("7886AC"), C("1C2248")
ROSA, ROSA2, ROSA3 = C("FF9EB8"), C("FF7C9C"), C("96345A")
VERMELHO, ESCURO = C("E23A34"), C("121420")


def rebite(m, label, color, at, r=0.13, vira=FRENTE, rot=(90, 0, 0), alto=0.7):
    cupula(m, label, color, at, rot, r, r * alto, 6, 2, vira=vira)


def roda(angulo, raio, z=0.0):
    """Um ponto em volta do meio, visto de frente: angulo em graus a partir do alto, no sentido do relógio."""
    a = math.radians(angulo)
    return Vector((raio * math.sin(a), raio * math.cos(a), z))


# ------------------------------------------------------------------------------------------------------------------------ COFRE!

SAFE_Y = 6.0  # o meio da porta acima da lona (Config.FX.TreadmillSets.Safe.Y): os pés do porco encostam nela
BOLTS = (-120, -60, 0, 60, 120)
PERNA = -1.44  # a perna sai de trás da moldura de ouro, sem furar a frente dela


def cofre():
    """O porco-cofre em pé na lona, de costas gordas: a moldura de ouro com os cinco ferrolhos, as orelhas, as patas e o rabinho enrolado."""
    m = lp.Model("JogoCofre", limit=1900, view=(-0.8, 0.35, -1.4), sharp=math.radians(48))
    m.pivot()
    volta(m, "Aro", OURO, [(3.2, -0.95), (3.22, -0.42), (3.34, -0.33), (4.0, -0.33), (4.2, -0.52), (4.16, -1.08)], 28)
    volta(m, "Corpo", ROSA, [(4.12, -0.95), (4.16, -1.3), (3.98, -1.9), (3.3, -2.3), (0.0, -2.48)], 26, casca=True)
    # por dentro: o forro de mel, o fundo e o chão de tábua
    mel, fundo = C("FFBE58"), C("E8963A")
    volta(m, "Dentro", mel, [(3.21, -0.36), (3.21, -2.1)], 24)
    disco(m, "Dentro", mel, 3.21, -2.1, 24)
    meia = math.sqrt(3.2 ** 2 - 2.1 ** 2)
    folha(m, "Tabua", fundo, [[Vector((-meia, -2.1, -0.4)), Vector((meia, -2.1, -0.4))], [Vector((-meia, -2.1, -2.1)), Vector((meia, -2.1, -2.1))]], longe=lambda c: Vector((0, 1, 0)))
    folha(m, "Tabua", fundo, [[Vector((-meia, -2.1, -0.4)), Vector((meia, -2.1, -0.4))], [Vector((-meia * 0.86, -2.36, -0.4)), Vector((meia * 0.86, -2.36, -0.4))]])
    for y in (0.6, -0.9):  # as prateleiras do fundo
        a = math.sqrt(3.2 ** 2 - y ** 2) * 0.98
        por(m, "Tabua", fundo, lp.shape_box, (0, y, -1.92), size=(2 * a, 0.14, 0.4))
    # os ferrolhos, por onde a trava corre
    for b in BOLTS:
        gira = lp.place(tuple(roda(b, 3.86, -0.33)), (0, 0, -b))
        linhas = []
        for k in range(7):
            a = math.pi * k / 6
            linhas.append([gira @ Vector((-(0.47 + 0.13 * math.cos(t)) * math.cos(a), 0.17 * math.sin(t), (0.47 + 0.13 * math.cos(t)) * math.sin(a) * 1.15)) for t in (2 * math.pi * j / 5 for j in range(5))])
        eixo = gira.to_3x3() @ Vector((0, 1, 0))
        base = gira @ Vector((0, 0, 0))

        def longe(c, eixo=eixo, base=base):
            d = c - base
            d -= eixo * d.dot(eixo)
            return (c - base) - d.normalized() * 0.47
        folha(m, "Aro", OURO, linhas, fecha=True, longe=longe)
    for b in (-150, -90, -30, 30, 90, 150, 180):
        rebite(m, "Aro", OURO, tuple(roda(b, 3.67, -0.35)), 0.19)
    # as orelhas, uma mais caída que a outra
    for s, tomba in ((-1, 34), (1, 26)):
        base = roda(s * 31, 3.95, -1.05)
        onde = lp.place(tuple(base), (12, s * 14, -s * tomba))
        contorno = lp.rounded_outline([(-0.86, -0.3), (0.86, -0.3), (0.95, 0.5), (s * 0.22, 1.72), (-0.95, 0.5)], [0.3, 0.3, 0.5, 0.36, 0.5], 2)  # o canto mais redondo que a borda, senão ela o engole
        por(m, "Corpo", ROSA, lp.shape_slab, vira=FRENTE @ onde, outline=contorno, depth=0.52, plane="XY", bevel=0.17, segments=2)
        dentro = lp.rounded_outline([(-0.5, 0.02), (0.5, 0.02), (0.56, 0.5), (s * 0.16, 1.28), (-0.56, 0.5)], [0.1, 0.1, 0.3, 0.2, 0.3], 1)
        por(m, "Orelha", ROSA2, lp.shape_slab, (0, 0, 0.27), vira=FRENTE @ onde, fora=lambda v: v.z < 0.26, outline=dentro, depth=0.12, plane="XY", bevel=0.05, segments=1)
    # as patas, com o casco partido
    chao = -SAFE_Y
    for s in (-1, 1):
        volta(m, "Corpo", ROSA, [(0.94, -3.05), (0.9, -4.1), (0.86, -4.9), (0.95, chao + 0.62)], 12, (s * 1.95, 0, PERNA), (0, 0, 0), casca=True)
        volta(m, "Casco", ROSA3, [(0.93, chao + 0.66), (1.03, chao + 0.5), (1.02, chao), (0.0, chao)], 12, (s * 1.95, 0, PERNA), (0, 0, 0), casca=True)
        por(m, "Fenda", ESCURO, lp.shape_box, (s * 1.95, chao + 0.28, PERNA + 0.98), fora=lambda v: v.z < PERNA + 1.01, size=(0.1, 0.56, 0.12))
    # o rabinho
    pts = [Vector((0.46 * math.sin(t * 7.4) * (1 - 0.35 * t), 0.5 + 0.46 * math.cos(t * 7.4) * (1 - 0.35 * t) + 0.1 * t, -2.35 - 1.1 * t)) for t in (k / 11 for k in range(12))]
    por(m, "Corpo", ROSA, lp.shape_tube, points=pts, radius=[0.24 - 0.13 * k / 11 for k in range(12)], segments=5, cap_rings=1)
    return m


def cara_do_porco(r):
    """A altura da bochecha em cada raio, a partir do meio do rosto."""
    return perfil([(0.0, 0.66), (0.5, 0.63), (0.9, 0.55), (1.25, 0.4), (1.48, 0.22), (1.6, 0.06)], r)


def na_cara(x, y, g=0.0):
    return Vector((x, y, cara_do_porco(math.hypot(x, y)) + g))


def porta():
    """A porta redonda: a beirada de aço com os rebites, a trilha escura do ponteiro com as marcas e, no meio, a cara do porco. A dobradiça é do lado
    esquerdo de quem olha e vai junto quando a porta salta fora; por trás, o miolo das travas, que aparece quando ela cai."""
    m = lp.Model("JogoPorta", limit=1500, view=(-0.5, 0.25, -1.4), sharp=math.radians(48))
    m.pivot()
    volta(m, "Aco", ACO, [(3.08, -0.26), (3.12, 0.0), (3.02, 0.16), (2.82, 0.2), (2.74, 0.09)], 30)
    volta(m, "Trilha", MARINHO, [(2.76, 0.1), (1.5, 0.1)], 30)
    for k in range(12):  # as marcas do relógio
        a = 30 * k
        lado = roda(a + 90, 1.0)
        meia, r0 = (0.07, 2.5) if k % 3 == 0 else (0.035, 2.58)
        folha(m, "Marca", CREME, [[roda(a, r0, 0.115) - lado * meia, roda(a, r0, 0.115) + lado * meia], [roda(a, 2.71, 0.115) - lado * meia, roda(a, 2.71, 0.115) + lado * meia]])
    volta(m, "Cara", ROSA, [(1.6, 0.06), (1.48, 0.22), (1.25, 0.4), (0.9, 0.55), (0.5, 0.63), (0.0, 0.66)], 24, casca=True)
    for s in (-1, 1):
        # a bochecha corada, a sobrancelha de susto e os cantos do sorriso
        centro = na_cara(s * 1.08, -0.34)
        n = Vector((s * 0.55, -0.17, 0.82)).normalized()
        u = Vector((0, 1, 0)).cross(n).normalized()
        w = n.cross(u)
        borda = [na_cara(*(centro + u * 0.27 * math.cos(t) + w * 0.19 * math.sin(t)).to_2d(), 0.012) for t in (2 * math.pi * k / 9 for k in range(9))]
        folha(m, "Bochecha", ROSA2, [borda, [centro + n * 0.03] * 9], fecha=True)
        por(m, "Traco", ROSA3, lp.shape_tube, points=[na_cara(s * 0.34, 1.12, 0.0), na_cara(s * 0.62, 1.2, 0.03), na_cara(s * 0.9, 1.05, 0.0)], radius=[0.045, 0.075, 0.045], segments=5, cap_rings=1)
    boca = [(-0.62, -0.93), (-0.36, -1.13), (0.0, -1.21), (0.36, -1.13), (0.62, -0.93)]
    por(m, "Traco", ROSA3, lp.shape_tube, points=[na_cara(x, y, 0.0) for x, y in boca], radius=[0.04, 0.065, 0.07, 0.065, 0.04], segments=5, cap_rings=1)
    for a in (-150, -90, -30, 30, 90, 150, 180):
        rebite(m, "Ouro", OURO, tuple(roda(a, 2.92, 0.17)), 0.12)
    # a dobradiça
    for y in (-0.95, 0.95):
        por(m, "Ouro", OURO, lp.shape_capsule, (-3.3, y, -0.05), length=0.42, radius=0.24, segments=8, rings=2)
        por(m, "Ouro", OURO, lp.shape_box, (-2.98, y, 0.05), size=(0.62, 0.34, 0.3), bevel=0.05)
    # as costas
    disco(m, "Costas", ACO2, 3.09, -0.26, 26, costas=True)
    for a in BOLTS:
        meio = roda(a, 1.55, -0.32)
        por(m, "Ouro", OURO, lp.shape_box, tuple(meio), (0, 0, -a), fora=lambda v: v.z > -0.27, size=(0.26, 2.3, 0.14))
    por(m, "Aco", ACO, lp.shape_dome, (0, 0, -0.26), (-90, 0, 0), radius=0.85, height=0.34, segments=12, rings=2)
    return m


def focinho():
    """O focinho, que é o volante: roda no próprio eixo, com três cabos de ouro."""
    m = lp.Model("JogoFocinho", limit=420, view=(-0.4, 0.3, -1.4), sharp=math.radians(52))
    m.pivot()
    volta(m, "Focinho", ROSA2, [(0.6, -0.16), (0.67, 0.04), (0.64, 0.26), (0.5, 0.38), (0.0, 0.36)], 16, casca=True)
    for s in (-1, 1):
        borda = [Vector((s * 0.22 + 0.115 * math.cos(t), 0.2 * math.sin(t), 0.385)) for t in (2 * math.pi * k / 9 for k in range(9))]
        folha(m, "Narina", ROSA3, [borda, [Vector((s * 0.22, 0, 0.405))] * 9], fecha=True)
    for a in (0, 120, 240):
        por(m, "Ouro", OURO, lp.shape_sweep, points=[roda(a, 0.55, 0.02), roda(a, 0.86, 0.06)], radius=0.085, segments=6, caps=False)
        por(m, "Ouro", OURO, lp.shape_sphere, tuple(roda(a, 0.93, 0.07)), radius=0.145, segments=7, rings=5)
    return m


def trava():
    """A trava: o pino de aço com a cinta de ouro. +Y é para fora da porta."""
    m = lp.Model("JogoTrava", limit=220, view=(-1.2, 0.5, -1.2), sharp=math.radians(48))
    m.pivot()
    volta(m, "Aco", ACO, [(0.3, -0.75), (0.3, 0.44), (0.22, 0.6), (0.0, 0.63)], 10, rot=(0, 0, 0), casca=True)
    volta(m, "Ouro", OURO, [(0.29, -0.02), (0.37, 0.04), (0.37, 0.2), (0.29, 0.26)], 10, rot=(0, 0, 0), casca=True)
    return m


def ponteiro():
    """O ponteiro: a seta clara de beirada escura, presa num anel de ouro que roda em volta da cara. +Y é para onde ele aponta."""
    m = lp.Model("JogoPonteiro", limit=460, view=(-0.4, 0.3, -1.4), sharp=math.radians(48))
    m.pivot()
    volta(m, "Ouro", OURO, [(1.6, -0.36), (1.62, -0.12), (1.72, -0.06), (1.81, -0.14), (1.82, -0.36)], 26)
    seta = [(-0.17, 1.66), (0.17, 1.66), (0.17, 2.04), (0.47, 2.04), (0.0, 2.8), (-0.47, 2.04), (-0.17, 2.04)]
    fora = [(-0.26, 1.6), (0.26, 1.6), (0.26, 1.94), (0.66, 1.94), (0.0, 2.98), (-0.66, 1.94), (-0.26, 1.94)]
    chapa(m, "Borda", MARINHO, lp.rounded_outline(fora, [0.05, 0.05, 0.02, 0.12, 0.1, 0.12, 0.02], 1), 0.16, 0.05, (0, 0, -0.12))
    chapa(m, "Seta", CREME, lp.rounded_outline(seta, [0.05, 0.05, 0.02, 0.09, 0.07, 0.09, 0.02], 1), 0.2, 0.07, (0, 0, 0.02))
    return m


# ------------------------------------------------------------------------------------------------------------------------ LASER!

def pilar():
    """O pé do poste do feixe, na beirada da lona (o poste, que estica, é da cena)."""
    m = lp.Model("JogoPilar", limit=260, view=(-1.0, 0.8, -1.2), sharp=math.radians(48))
    m.pivot()
    volta(m, "Pe", MARINHO, [(0.62, 0.0), (0.6, 0.12), (0.5, 0.2), (0.3, 0.22)], 12, rot=(0, 0, 0), vira=RETO, casca=True)
    volta(m, "Ouro", OURO, [(0.4, 0.2), (0.36, 0.3), (0.2, 0.42), (0.17, 0.62), (0.1, 0.64)], 10, rot=(0, 0, 0), vira=RETO, casca=True)
    return m


def lente():
    """O olho do feixe: um vigia de museu com orelhinha de guaxinim. A lente de vidro, com a lâmpada acesa dentro, olha para a frente (-Z);
    a cor (vermelho ou azul) vem do feixe, que o jogo põe na boca da lente."""
    m = lp.Model("JogoLente", limit=460, view=(-0.8, 0.4, -1.4), sharp=math.radians(52))
    m.pivot()
    volta(m, "Corpo", MARINHO, [(0.3, 0.26), (0.4, 0.12), (0.42, -0.14), (0.32, -0.4), (0.0, -0.5)], 12, casca=True)
    volta(m, "Ouro", OURO, [(0.24, 0.2), (0.29, 0.36), (0.38, 0.34), (0.41, 0.18), (0.36, 0.12)], 12)
    for s in (-1, 1):
        por(m, "Corpo", MARINHO, lp.shape_sphere, (s * 0.27, 0.38, -0.1), (0, 0, s * -26), (0.15, 0.2, 0.09), radius=1.0, segments=6, rings=4)
        cupula(m, "Ouro", OURO, (s * 0.278, 0.392, -0.03), (90, 0, 0), 0.085, 0.07, 7, scale=(1, 1, 1.25))
    por(m, "Lampada", C("FFF4E0"), lp.shape_sphere, (0, 0, 0.24), radius=0.14, segments=8, rings=5, material="Neon")
    por(m, "Vidro", C("E6F0FF"), lp.shape_dome, (0, 0, 0.26), (90, 0, 0), fora=lambda v: v.z < 0.27, radius=0.27, height=0.24, segments=10, rings=3, material="Glass")
    return m


# ------------------------------------------------------------------------------------------------------------------------ CHINELADA!

def bueiro():
    """A boca do bueiro, no chão do palco: o anel de ferro com os parafusos e o fundo escuro."""
    m = lp.Model("JogoBueiro", limit=360, view=(-0.7, 1.1, -1.2), sharp=math.radians(48))
    m.pivot()
    volta(m, "Ferro", ACO2, [(1.56, 0.0), (1.53, 0.12), (1.44, 0.17), (1.27, 0.17), (1.22, 0.1), (1.16, 0.03)], 22, rot=(0, 0, 0), vira=RETO)
    folha(m, "Fundo", ESCURO, [[Vector((1.18 * math.sin(2 * math.pi * k / 18), 0.035, 1.18 * math.cos(2 * math.pi * k / 18))) for k in range(18)], [Vector((0, 0.035, 0))] * 18], fecha=True, vira=RETO, longe=lambda c: Vector((0, 1, 0)))
    for k in range(4):
        a = math.radians(45 + 90 * k)
        rebite(m, "Ouro", OURO, (1.36 * math.sin(a), 0.165, 1.36 * math.cos(a)), 0.1, RETO, (0, 0, 0), 0.6)
    return m


def tampa():
    """A tampa: ferro com o gomo em volta e a máscara de ouro no meio, que é a mesma dos dois lados (ela gira para abrir em cada lado da esteira)."""
    m = lp.Model("JogoTampa", limit=460, view=(-0.7, 1.1, -1.2), sharp=math.radians(48))
    m.pivot()
    volta(m, "Ferro", ACO2, [(1.08, 0.0), (1.19, 0.05), (1.19, 0.14), (1.1, 0.2), (0.98, 0.2), (0.94, 0.14)], 20, rot=(0, 0, 0), vira=RETO)
    folha(m, "Prato", C("4A5680"), [[Vector((0.95 * math.sin(2 * math.pi * k / 20), 0.145, 0.95 * math.cos(2 * math.pi * k / 20))) for k in range(20)], [Vector((0, 0.145, 0))] * 20], fecha=True, vira=RETO, longe=lambda c: Vector((0, 1, 0)))
    folha(m, "Baixo", MARINHO, [[Vector((1.09 * math.sin(2 * math.pi * k / 16), 0.0, 1.09 * math.cos(2 * math.pi * k / 16))) for k in range(16)], [Vector((0, 0.0, 0))] * 16], fecha=True, vira=RETO, longe=lambda c: Vector((0, -1, 0)))
    for s in (-1, 1):
        por(m, "Baixo", C("4A5680"), lp.shape_box, (0, -0.03, s * 0.4), vira=RETO, size=(1.7, 0.1, 0.14))
    # a máscara: o comprido dela corre no Z (de um lado ao outro de quem corre)
    meio = [(-0.8, 0.0), (-0.72, 0.17), (-0.5, 0.31), (-0.24, 0.27), (0.0, 0.13), (0.24, 0.27), (0.5, 0.31), (0.72, 0.17), (0.8, 0.0)]
    contorno = [(z, x) for z, x in meio] + [(z, -x) for z, x in reversed(meio[1:-1])]
    deita = lp.place((0, 0.145, 0), (0, 90, 0)) @ lp.place((0, 0, 0), (-90, 0, 0))
    por(m, "Ouro", OURO, lp.shape_slab, (0, 0, 0.035), vira=deita, fora=lambda v: v.z < 0.02, outline=contorno, depth=0.09, plane="XY", bevel=0.03, segments=1)
    for s in (-1, 1):
        borda = [Vector((s * 0.42 + 0.15 * math.cos(t), 0.125 * math.sin(t), 0.085)) for t in (2 * math.pi * k / 9 for k in range(9))]
        folha(m, "Prato", C("4A5680"), [borda, [Vector((s * 0.42, 0, 0.088))] * 9], fecha=True, vira=deita)
    for k in range(6):
        if k % 3 != 0:
            a = math.radians(60 * k)
            for d in (-12, 12):
                b = a + math.radians(d)
                por(m, "Ferro", ACO2, lp.shape_box, (0.74 * math.sin(b + math.pi / 2), 0.15, 0.74 * math.cos(b + math.pi / 2)), (0, math.degrees(b), 0), vira=RETO, fora=lambda v: v.y < 0.14, size=(0.26, 0.09, 0.1))
    return m


# ---- os bustos

CHIN = 30  # quantos graus a cabeça olha para cima (Config.FX.TreadmillSets.Slap.Chin: o teste confere)

GENTE = {  # a pele, de quanto a cabeça cresce e a que altura fica o meio dela, da beirada do bueiro para cima
    "Novato": ((252, 204, 168), 1.3, 1.62), "Magrela": ((190, 126, 84), 1.06, 1.86), "Bigode": ((124, 78, 54), 1.28, 1.62), "Coxinha": ((248, 196, 156), 1.34, 1.6),
    "Lurdinha": ((240, 188, 152), 1.3, 1.6),
}
FORA_DA_CARA = ("HeadPisca", "HeadPiscaRisco", "HeadBrava")  # o olho fechado e a sobrancelha de bravo: aqui ele está de olho arregalado


def trazer(m, label, origem, leva, serve):
    """As peças de outro modelo nosso que servem, no lugar delas aqui."""
    for g in origem.groups.values():
        if g.get("exact") or not serve(g["label"]):
            continue
        bm = g["bm"].copy()
        for v in bm.verts:
            v.co = leva(v.co)
        mesh = lp.bpy.data.meshes.new("tmp")
        bm.to_mesh(mesh)
        bm.free()
        m.join(label, g["color"], g["material"], mesh)


def ombros(m, label, cor, gola, largo=1.02):
    """O peito que sai do buraco, com o ombro redondo: some na beirada."""
    linha = [(0.0, 0.98), (0.42, 0.93), (0.74, 0.78), (0.93, 0.5), (1.0, 0.1), (0.98, -0.05)]
    rows = [[Vector((r * largo * math.sin(t), y, -0.72 * r * math.cos(t))) for t in (2 * math.pi * k / 14 for k in range(14))] for r, y in linha]
    folha(m, label, cor, rows, fecha=True, vira=RETO, longe=(0, 0.2, 0))
    if gola:
        rows = [[Vector((r * math.sin(t), y, -0.82 * r * math.cos(t))) for t in (2 * math.pi * k / 12 for k in range(12))] for r, y in ((0.5, 0.86), (0.56, 0.97), (0.44, 1.08))]
        folha(m, label, gola, rows, fecha=True, vira=RETO, longe=(0, 0.9, 0))


def maos(m, label, pele, x=0.78, z=-1.02, r=0.2):
    """As duas mãos agarradas na beirada, com os dedos por cima."""
    for s in (-1, 1):
        por(m, label, pele, lp.shape_sphere, (s * x, 0.2, z + 0.12), (0, 0, 0), (1.25, 0.72, 0.9), vira=RETO, radius=r * 1.2, segments=8, rings=5)
        for k in (-1, 0, 1):
            por(m, label, pele, lp.shape_tube, vira=RETO, points=[(s * x + k * 0.145, 0.27, z + 0.02), (s * x + k * 0.155, 0.23, z - 0.16), (s * x + k * 0.155, 0.08, z - 0.2)], radius=[0.075, 0.08, 0.07], segments=5, cap_rings=1)


def cabecas():
    """Os seis bustos no mesmo lugar, cada um com o rótulo dele: a cabeça é a do guarda da rua (Policiais.py) e a do Caramelo da casa (Caes.py), maior."""
    import Caes
    import Pedestres as P
    import Policiais as G
    m = lp.Model("JogoCabecas", limit=9000, view=(-0.5, 0.25, -1.4), sharp=lp.ORGANIC_ANGLE)
    m.pivot()
    for label in list(GENTE) + ["Caramelo"]:
        m.separate(label)
    pescoco = Vector((0, G.NECK_Y, 0))
    olha = lp.place((0, 0.95, 0), (CHIN, 0, 0)) @ lp.place((0, -0.95, 0), (0, 0, 0))  # a cabeça olha para cima, para quem corre
    for nome, (pele, k, y) in GENTE.items():
        origem = G.PEOPLE["Pol" + nome]()
        who = G.Farda(nome)
        cor = lp.rgb(*pele)

        def leva(v, k=k, y=y, nome=nome, who=who):
            p = Vector(v)
            if nome == "Magrela":  # a cabeça dele vem encolhida e lá no alto (raise_head): a conta ao contrário
                p = pescoco + ((p - pescoco) * who.head - G.GIRAFFE[1]) / G.GIRAFFE[0]
            return olha @ Vector((p.x * k, (p.y - P.HEAD_Y) * k + y, p.z * k))
        trazer(m, nome, origem, leva, lambda label: label.startswith("Head") and label not in FORA_DA_CARA)
        if nome != "Magrela":
            mold = lp.Model("tmp", limit=99999)
            mold.add("Cabeca", cor, P.shape_skull, segments=14, rings=8)
            for s in (-1, 1):
                if nome != "Novato":
                    mold.sphere("Cabeca", cor, 0.18, (s * 0.71, P.HEAD_Y - 0.1, 0.06), scale=(0.55, 1, 0.8), segments=6, rings=3)
            nariz = P.face(0, -0.12)
            if nome != "Bigode":
                mold.sphere("Cabeca", cor, 0.135, (0, nariz.y, nariz.z - 0.02), scale=(1, 0.8, 0.9), segments=7, rings=3)
            trazer(m, nome, mold, leva, lambda label: True)
        ombros(m, nome, G.BLUE, G.NIGHT, 1.12 if nome == "Coxinha" else 0.88 if nome == "Magrela" else 1.0)
        maos(m, nome, cor)
    # o caramelo: a cabeça da nossa casinha, o lenço e as patas na beirada
    origem = Caes.caramelo()
    k, meio = 1.28, Vector((0, 1.2, -0.72))
    olha = lp.place((0, 0.8, 0), (CHIN, 0, 0)) @ lp.place((0, -0.8, 0), (0, 0, 0))
    trazer(m, "Caramelo", origem, lambda v: olha @ Vector((v.x * k, (v.y - meio.y) * k + 0.72, (v.z - meio.z) * k * 0.94)), lambda label: label in ("Cabeca", "Boca", "OlhoE", "OlhoD", "OrelhaE", "OrelhaD"))
    ombros(m, "Caramelo", Caes.PELO, None, 0.86)
    folha(m, "Caramelo", Caes.VERMELHO, [[Vector((r * math.sin(t), y - (0.34 * max(0.0, math.cos(t)) ** 6 if y < 0.75 else 0), -0.8 * r * math.cos(t))) for t in (2 * math.pi * j / 14 for j in range(14))] for r, y in ((0.78, 0.66), (0.86, 0.72), (0.66, 0.92))],
          fecha=True, vira=RETO, longe=(0, 0.7, 0))
    for s in (-1, 1):
        por(m, "Caramelo", Caes.BRANCO, lp.shape_sphere, (s * 0.72, 0.2, -0.98), (0, 0, 0), (0.27, 0.19, 0.3), vira=RETO, radius=1.0, segments=9, rings=6)
        for d in (-1, 1):
            por(m, "Caramelo", Caes.PELO3, lp.shape_tube, vira=RETO, points=[(s * 0.72 + d * 0.085, 0.27, -1.2), (s * 0.72 + d * 0.09, 0.16, -1.29)], radius=[0.022, 0.026], segments=4, cap_rings=1)
    return m


# ------------------------------------------------------------------------------------------------------------------------ PILHA!

def caminhao():
    """O caminhãozinho de feira: a carroceria de tábua (o tampo a 1,55 do chão) e a cabine vermelha de olhos arregalados, para o -X."""
    m = lp.Model("JogoCaminhao", limit=1700, view=(-0.8, 0.5, -1.3), sharp=math.radians(48))
    m.pivot()
    tabua, vidro, pneu = C("F0A048"), C("9CDCF4"), C("22242E")
    por(m, "Chassi", MARINHO, lp.shape_box, (-0.95, 0.86, 0), vira=RETO, size=(5.9, 0.34, 1.1), bevel=0.08)
    # a carroceria: o estrado, as guardas baixas e a cabeceira
    por(m, "Tabua", tabua, lp.shape_box, (0.02, 1.38, 0), vira=RETO, size=(4.05, 0.34, 2.06), bevel=0.06)
    for s in (-1, 1):
        por(m, "Guarda", VERMELHO, lp.shape_box, (0.02, 1.58, s * 1.04), vira=RETO, size=(4.15, 0.56, 0.13), bevel=0.05)
        for x in (-1.3, 0.02, 1.34):
            por(m, "Friso", CREME, lp.shape_box, (x, 1.58, s * 1.115), vira=RETO, fora=lambda v: s * v.z < 1.09, size=(0.92, 0.2, 0.05))
    por(m, "Guarda", VERMELHO, lp.shape_box, (2.06, 1.58, 0), vira=RETO, size=(0.13, 0.56, 2.1), bevel=0.05)
    por(m, "Guarda", VERMELHO, lp.shape_box, (-2.02, 1.86, 0), vira=RETO, size=(0.14, 1.1, 2.1), bevel=0.05)
    # a cabine: o perfil redondo, de lado
    perfil_ = [(-4.12, 0.86), (-4.16, 1.66), (-3.8, 1.98), (-3.54, 2.96), (-2.36, 3.0), (-2.2, 0.86)]
    por(m, "Cabine", VERMELHO, lp.shape_slab, vira=RETO, outline=lp.rounded_outline(perfil_, [0.24, 0.3, 0.3, 0.36, 0.32, 0.24], 3), depth=1.96, plane="XY", bevel=0.2, segments=2)
    lateral = lp.rounded_outline([(-3.6, 1.95), (-3.38, 2.68), (-2.62, 2.7), (-2.56, 1.95)], 0.12, 2)
    for s in (-1, 1):
        por(m, "Vidro", vidro, lp.shape_slab, (0, 0, s * 0.98), vira=RETO, fora=lambda v: s * v.z < 0.975, outline=lateral, depth=0.06, plane="XY", bevel=0.02, segments=1)
        por(m, "Friso", CREME, lp.shape_box, (-3.08, 1.52, s * 0.985), vira=RETO, fora=lambda v: s * v.z < 0.97, size=(1.7, 0.14, 0.05))
        por(m, "Aco", ACO, lp.shape_box, (-2.6, 1.72, s * 1.0), vira=RETO, size=(0.28, 0.08, 0.08))
        # o olho: o farol grande, com a pupila
        por(m, "Farol", CREME, lp.shape_dome, (-4.12, 1.42, s * 0.52), (0, 0, 90), (1.1, 1, 1), vira=RETO, radius=0.3, height=0.2, segments=10, rings=2)
        por(m, "Chassi", MARINHO, lp.shape_dome, (-4.28, 1.4, s * 0.44), (0, 0, 90), vira=RETO, radius=0.12, height=0.08, segments=7, rings=1)
    # o para-brisa, deitado na frente da cabine
    a, b = Vector((-3.775, 2.07, 0)), Vector((-3.582, 2.8, 0))
    n = Vector((-(b - a).y, (b - a).x, 0)).normalized() * 0.03
    folha(m, "Vidro", vidro, [[a + n + Vector((0, 0, z)) for z in (-0.72, 0.72)], [b + n + Vector((0, 0, z)) for z in (-0.66, 0.66)]], vira=RETO, longe=lambda c: Vector((-1, 0.2, 0)))
    # a boca: a grade que sorri, e o para-choque
    por(m, "Chassi", MARINHO, lp.shape_tube, vira=RETO, points=[(-4.12, 1.12, -0.56), (-4.17, 1.0, -0.3), (-4.18, 0.97, 0), (-4.17, 1.0, 0.3), (-4.12, 1.12, 0.56)], radius=0.075, segments=5, cap_rings=1)
    por(m, "Aco", ACO, lp.shape_capsule, (-4.2, 0.72, 0), (90, 0, 0), vira=RETO, length=1.7, radius=0.15, segments=7, rings=2)
    # o cano de descarga, atrás da cabine
    por(m, "Aco", ACO, lp.shape_sweep, vira=RETO, points=[(-2.12, 0.9, -0.82), (-2.12, 3.1, -0.82), (-1.95, 3.4, -0.82)], radius=[0.1, 0.1, 0.115], segments=6)
    for x in (-3.15, 1.15):
        for s in (-1, 1):
            volta(m, "Pneu", pneu, [(0.34, -0.24), (0.56, -0.25), (0.64, -0.12), (0.64, 0.12), (0.56, 0.25), (0.34, 0.24)], 13, (x, 0.64, s * 0.84), (90, 0, 0), vira=RETO)
            por(m, "Calota", OURO, lp.shape_dome, (x, 0.64, s * 1.03), (s * 90, 0, 0), vira=RETO, radius=0.36, height=0.13, segments=9, rings=2)
    return m


def guindaste():
    """O guindaste: a lança treliçada, a cabine com o guaxinim operando e o contrapeso. A origem é a ponta de onde sai a corda; o mastro desce no x de
    5,3 a 6,1 e o que passa do chão fica embaixo dele."""
    m = lp.Model("JogoGuindaste", limit=1900, view=(-0.5, 0.3, -1.4), sharp=math.radians(48))
    m.pivot()
    amarelo, cinza = C("FFC034"), C("8C98BC")
    x0, x1 = -1.3, 9.0
    baixo, alto, larg = 0.14, 0.82, 0.3

    def cano(a, b, r=0.055, seg=3, label="Trelica", cor=amarelo):
        por(m, label, cor, lp.shape_sweep, vira=RETO, points=[a, b], radius=r, segments=seg, caps=False)
    for z in (-larg, larg):
        por(m, "Trelica", amarelo, lp.shape_sweep, vira=RETO, points=[(x0, baixo, z), (x1, baixo, z)], radius=0.1, segments=5)
    por(m, "Trelica", amarelo, lp.shape_sweep, vira=RETO, points=[(x0 + 0.3, alto, 0), (x1 - 0.2, alto, 0)], radius=0.1, segments=5)
    passo = 12
    for k in range(passo):
        a, b = x0 + (x1 - x0) * k / passo, x0 + (x1 - x0) * (k + 0.5) / passo
        c = x0 + (x1 - x0) * (k + 1) / passo
        for z in (-larg, larg):
            cano((a, baixo, z), (b, alto, 0))
            cano((b, alto, 0), (c, baixo, z))
    for x in (x0, x1):
        por(m, "Trelica", amarelo, lp.shape_box, (x, baixo + 0.12, 0), vira=RETO, size=(0.16, 0.42, 0.78), bevel=0.05)
    # o carrinho da corda e a bandeirinha da ponta
    por(m, "Escuro", MARINHO, lp.shape_box, (0, 0.0, 0), vira=RETO, size=(0.9, 0.24, 0.82), bevel=0.07)
    por(m, "Escuro", MARINHO, lp.shape_cylinder, (0, -0.1, 0), vira=RETO, length=0.3, radius=0.24, segments=10, axis="Z")
    cano((x0, 0.3, 0), (x0, 1.5, 0), 0.04, 4)
    folha(m, "Bandeira", VERMELHO, [[Vector((x0, 1.5, 0.012)), Vector((x0 + 0.42, 1.36, 0.06)), Vector((x0 + 0.85, 1.26, -0.02))], [Vector((x0, 0.95, 0.012)), Vector((x0 + 0.42, 1.0, 0.06)), Vector((x0 + 0.85, 1.2, -0.02))]], vira=RETO)
    folha(m, "Bandeira", VERMELHO, [[Vector((x0, 1.5, 0.0)), Vector((x0 + 0.42, 1.36, 0.05)), Vector((x0 + 0.85, 1.26, -0.03))], [Vector((x0, 0.95, 0.0)), Vector((x0 + 0.42, 1.0, 0.05)), Vector((x0 + 0.85, 1.2, -0.03))]], vira=RETO, longe=lambda c: Vector((0, 0, -1)))
    # o mastro: quatro colunas e as travessas em zigue-zague
    a, b, fundo_ = 5.3, 6.1, -23.8
    for x in (a, b):
        for z in (-0.4, 0.4):
            por(m, "Trelica", amarelo, lp.shape_sweep, vira=RETO, points=[(x, 0.2, z), (x, fundo_, z)], radius=0.11, segments=5, caps=False)
    y, k = 0.1, 0
    while y > fundo_ + 1.5:
        for z in (-0.4, 0.4):
            cano((a if k % 2 == 0 else b, y, z), (b if k % 2 == 0 else a, y - 1.5, z), 0.06)
        for x in (a, b):
            cano((x, y, -0.4 if k % 2 == 0 else 0.4), (x, y - 1.5, 0.4 if k % 2 == 0 else -0.4), 0.06)
        y, k = y - 1.5, k + 1
    # o bico do mastro, com os dois cabos que seguram a lança
    for x in (a, b):
        for z in (-0.35, 0.35):
            cano((x, 0.8, z * 0.4), (5.7, 2.5, 0), 0.075, 4)
    for x in (0.6, 8.6):
        cano((5.7, 2.45, 0), (x, alto + 0.05, 0), 0.035, 3, "Escuro", MARINHO)
    # o contrapeso pendurado na outra ponta
    por(m, "Peso", cinza, lp.shape_box, (8.25, -0.62, 0), vira=RETO, size=(1.25, 1.4, 1.25), bevel=0.14, segments=2)
    for z in (-larg, larg):
        por(m, "Escuro", MARINHO, lp.shape_box, (8.25, 0.1, z), vira=RETO, size=(0.7, 0.3, 0.14))
    # a cabine, com o guaxinim na janela (dos dois lados)
    cy = -1.2
    por(m, "Cabine", VERMELHO, lp.shape_box, (4.55, cy - 0.42, 0), vira=RETO, size=(1.35, 0.72, 1.3), bevel=0.12, segments=2)
    por(m, "Cabine", VERMELHO, lp.shape_box, (4.55, cy + 0.82, 0), vira=RETO, size=(1.5, 0.22, 1.46), bevel=0.09, segments=2)
    for x in (3.98, 5.12):
        for z in (-0.55, 0.55):
            por(m, "Cabine", VERMELHO, lp.shape_box, (x, cy + 0.32, z), vira=RETO, size=(0.12, 0.9, 0.12))
    por(m, "Bicho", CREME, lp.shape_sphere, (4.5, cy + 0.26, 0), vira=RETO, scale=(0.42, 0.4, 0.44), radius=1.0, segments=10, rings=7)
    for s in (-1, 1):
        for d in (-1, 1):
            por(m, "Bicho", CREME, lp.shape_sphere, (4.5 + d * 0.27, cy + 0.6, s * 0.12), (0, 0, d * -24), (0.13, 0.15, 0.09), vira=RETO, radius=1.0, segments=6, rings=4)
        tira = [[Vector((4.5 + 0.45 * math.sin(t) , cy + 0.31 + dy + 0.05 * math.cos(2 * t), s * 0.47 * math.cos(t))) for t in (math.radians(-66 + 22 * j) for j in range(7))] for dy in (0.12, -0.1)]
        folha(m, "Escuro", MARINHO, tira, vira=RETO, longe=lambda c, s=s: Vector((0, 0, s)))
        for d in (-1, 1):
            por(m, "Bicho", CREME, lp.shape_dome, (4.5 + d * 0.16, cy + 0.33, s * 0.44), (s * 90, 0, 0), vira=RETO, radius=0.075, height=0.05, segments=6, rings=1)
        por(m, "Escuro", MARINHO, lp.shape_sphere, (4.5, cy + 0.13, s * 0.46), vira=RETO, radius=0.06, segments=5, rings=3)
    return m


SACOLAS = {"Verde": (C("44B45C"), C("1F7A3C"), CREME), "Clara": (C("FFE9B4"), C("1F7A3C"), C("1F7A3C"))}  # o pano, as tiras e o cifrão da moeda


def sacola():
    """A sacola de dinheiro deitada (3,2 x 0,95 x 1,7, o pé no y = 0): a verde e a clara, uma em cima da outra na pilha. Ela estica no X quando um pedaço
    fica para trás."""
    m = lp.Model("JogoSacola", limit=1000, view=(-0.6, 0.5, -1.3), sharp=math.radians(52))
    m.pivot()
    for label in SACOLAS:
        m.separate(label)
    volta_ = lp.rounded_outline([(-0.85, 0.0), (0.85, 0.0), (0.85, 0.95), (-0.85, 0.95)], 0.3, 2)  # (z, y)
    for label, (pano, tira, letra) in SACOLAS.items():
        def fofa(bm, **kw):
            lp.shape_slab(bm, **kw)
            for v in bm.verts:  # a barriga: um tiquinho mais larga no meio
                k = 1 - (v.co.x / 1.6) ** 2
                v.co.z *= 1 + 0.045 * k
        por(m, label, pano, fofa, vira=RETO, outline=volta_, depth=3.2, plane="ZY", bevel=0.2, segments=2)
        for x in (-0.92, 0.92):
            rows = [[Vector((x + dx, 0.475 + (y - 0.475) * g, z * g * 1.04)) for z, y in volta_] for dx, g in ((-0.15, 1.0), (-0.13, 1.035), (0.13, 1.035), (0.15, 1.0))]
            folha(m, label, tira, rows, fecha=True, vira=RETO, longe=lambda c: Vector((0, c.y - 0.475, c.z)))
        for s in (-1, 1):
            lado = RETO if s > 0 else FRENTE
            volta(m, label, OURO, [(0.35, 0.82), (0.35, 0.95), (0.29, 1.0), (0.0, 1.0)], 12, (0, 0.475, 0), vira=lado, casca=True)
            s_ = [(0.13, 0.1), (0.04, 0.16), (-0.09, 0.14), (-0.12, 0.055), (-0.03, 0.0), (0.08, -0.05), (0.12, -0.13), (0.03, -0.18), (-0.08, -0.165), (-0.135, -0.1)]
            fita = []
            for k, (a, b) in enumerate(s_):
                p, q = s_[max(0, k - 1)], s_[min(len(s_) - 1, k + 1)]
                d = Vector((q[0] - p[0], q[1] - p[1])).normalized() * 0.036
                fita.append([Vector((a - d.y, 0.475 + b + d.x, 1.012)), Vector((a + d.y, 0.475 + b - d.x, 1.012))])
            folha(m, label, C("1F7A3C"), fita, vira=lado)
            for y0, y1 in ((0.13, 0.225), (-0.235, -0.14)):
                folha(m, label, C("1F7A3C"), [[Vector((-0.028, 0.475 + y1, 1.012)), Vector((0.028, 0.475 + y1, 1.012))], [Vector((-0.028, 0.475 + y0, 1.012)), Vector((0.028, 0.475 + y0, 1.012))]], vira=lado)
    return m


MODELOS = {
    "QuadroJogos": quadro, "JogoCofre": cofre, "JogoPorta": porta, "JogoFocinho": focinho, "JogoTrava": trava, "JogoPonteiro": ponteiro, "JogoPilar": pilar,
    "JogoLente": lente, "JogoBueiro": bueiro, "JogoTampa": tampa, "JogoCabecas": cabecas, "JogoCaminhao": caminhao, "JogoGuindaste": guindaste, "JogoSacola": sacola,
}


def build(only=None):
    return [faz() for name, faz in MODELOS.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(lambda: build(sys.argv[1:]))
