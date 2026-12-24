"""Nomes em letras 3D gordinhas, com borda e sombra, uma malha por idioma. Um arquivo só, de propósito: usam as entradas das zonas (Entradas.py) e
os letreiros das lojas (Letreiros.py). Não gera modelo nenhum sozinho.

COMO USAR (uma linha):
  Letras3D.idiomas(m, "Nome", {"Pt": "PRAIA", "En": "BEACH"}, lambda rotulo, texto: Letras3D.nome(m, rotulo, texto, "Sniglet-ExtraBold",
      alt=5, pos=(0, 18, .4), cor=(255, 92, 58), largura=30, borda=((255, 255, 255), .35), sombra=((20, 60, 90), .5, -.5)))

O idioma: as peças saem com o nome NomePt_<cor> e NomeEn_<cor> (qualquer rótulo terminado em Pt ou En). A âncora leva Alpha_NomeEn = 1 (sem a
tela, vale o português) e o WorldSigns (localizeMesh) mostra a cada pessoa só a do idioma dela: a do outro fica com Transparency 1. Nada mais
precisa ser ligado: basta o rótulo terminar em Pt ou En.

Coordenadas de frente (u, v, w): u para a DIREITA de quem lê, v para cima, w para FORA (para quem lê). `frente` leva isso para o Roblox:
OLHA_X (arcos: quem lê vem andando para +X, a cara olha -X) ou OLHA_Z (lojas: a cara olha -Z).

As camadas, de trás para a frente: a sombra (uma chapa só, escorrida para o lado, como o pintor de placa faz), a borda (a palavra inteira
engordada numa peça só) e as letras (com a beirada chanfrada, ou estufadas como boia com almofada=). Nada tem costas (o nome encosta numa
placa), a não ser com costas=True. Duas linhas numa borda só (o logo): escreve() cada uma, contorno() com as duas, corpo() em cada uma.
Letra: arquivos .ttf livres (OFL) em fontes/. Letra de tubo (luz) e de tábua pregada: tubos() e tabuas(), com o alfabeto TRACOS."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.geometry import tessellate_polygon  # noqa: E402

FONTES = [os.path.join(HERE, "fontes"), os.path.join(HERE, "..", "capa")]  # a do logo (Bangers) já mora com as capas
OLHA_X = Matrix(((0, 0, -1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))  # (u, v, w) -> x = -w, y = v, z = u
OLHA_Z = Matrix.Rotation(math.pi, 4, "Y")  # (u, v, w) -> x = -u, y = v, z = -w


# ------------------------------------------------------------------------------------------------- contornos
def area(pts):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) / 2


def dentro_de(p, pts):
    """O ponto está dentro do contorno?"""
    out, (x, y) = False, p
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            out = not out
    return out


def _reta(pts, tol):
    """Douglas-Peucker numa linha aberta."""
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    best, k = 0.0, 0
    for i in range(1, len(pts) - 1):
        p = pts[i]
        d = abs((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / n if n > 1e-9 else math.hypot(p[0] - a[0], p[1] - a[1])
        if d > best:
            best, k = d, i
    if best <= tol:
        return [a, b]
    return _reta(pts[:k + 1], tol)[:-1] + _reta(pts[k:], tol)


def enxuga(pts, tol):
    """O contorno fechado com menos pontos, a no máximo tol do original."""
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-6:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-6:
        out.pop()
    if len(out) < 5:
        return out
    # começa num canto de verdade (o ponto mais longe do meio) e parte no mais longe dele
    cx, cy = sum(p[0] for p in out) / len(out), sum(p[1] for p in out) / len(out)
    k = max(range(len(out)), key=lambda i: (out[i][0] - cx) ** 2 + (out[i][1] - cy) ** 2)
    out = out[k:] + out[:k]
    j = max(range(len(out)), key=lambda i: (out[i][0] - out[0][0]) ** 2 + (out[i][1] - out[0][1]) ** 2)
    return _reta(out[:j + 1], tol)[:-1] + _reta(out[j:] + out[:1], tol)[:-1]


def grupos(loops):
    """[fora, furo, furo...] por pedaço cheio: o de fora no sentido anti-horário e os furos no horário."""
    loops = [p for p in loops if len(p) >= 3 and abs(area(p)) > 1e-4]
    fundo = [sum(1 for q in loops if q is not p and dentro_de(p[0], q)) for p in loops]
    out = []
    for p, k in zip(loops, fundo):
        if k % 2 == 0:
            furos = [q for q, d in zip(loops, fundo) if d == k + 1 and dentro_de(q[0], p)]
            out.append([p if area(p) > 0 else p[::-1]] + [q if area(q) < 0 else q[::-1] for q in furos])
    return out


def encolhe(pts, d):
    """O contorno d para dentro do cheio (d < 0: para fora), com o mesmo número de pontos: vale para o de fora (anti-horário) e para o
    furo (horário)."""
    ps = [Vector(p) for p in pts]
    n, out = len(ps), []
    for i in range(n):
        a, b = (ps[i] - ps[i - 1]).normalized(), (ps[(i + 1) % n] - ps[i]).normalized()
        na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x))
        k = na + nb
        out.append(tuple(ps[i] + k / max(k.dot(na), .55) * d))
    return out


_FONTES = {}


def _fonte(nome):
    if nome not in bpy.data.fonts.keys() or nome not in _FONTES:
        achou = next(p for p in (os.path.normpath(os.path.join(d, nome + ".ttf")) for d in FONTES) if os.path.exists(p))
        _FONTES[nome] = bpy.data.fonts.load(achou)
    return _FONTES[nome]


def _bezier(p0, h0, h1, p1, n):
    for k in range(n):
        t = k / n
        s = 1 - t
        yield tuple(s * s * s * p0[i] + 3 * s * s * t * h0[i] + 3 * s * t * t * h1[i] + t * t * t * p1[i] for i in range(2))


def palavra(texto, fonte, alt, espaco=1.0, tol=.012, inclina=0.0):
    """As letras do texto (sem os espaços), na ordem: [{"ch", "partes": [[fora, furo...]...], "u": (esquerda, direita)}], com a palavra
    centrada em u = 0 e a altura da maiúscula de v = -alt/2 a alt/2. tol: quanto o contorno pode sair do lugar (parte da altura)."""
    curve = bpy.data.curves.new("palavra", "FONT")
    curve.body = texto
    curve.font = _fonte(fonte)
    curve.size = 1.0
    curve.space_character = espaco
    curve.shear = inclina
    obj = bpy.data.objects.new("palavra", curve)
    bpy.context.scene.collection.objects.link(obj)
    done = obj.to_curve(bpy.context.evaluated_depsgraph_get())
    loops = []
    for sp in done.splines:
        pts = []
        bz = sp.bezier_points
        for a, b in zip(bz, list(bz[1:]) + [bz[0]]):
            reto = (a.handle_right - a.co).length < 1e-5 and (b.handle_left - b.co).length < 1e-5
            liso = abs((b.co - a.co).to_2d().normalized().cross((a.handle_right - a.co).to_2d())) < 1e-4 and \
                abs((b.co - a.co).to_2d().normalized().cross((b.handle_left - b.co).to_2d())) < 1e-4
            pts += list(_bezier(a.co, a.handle_right, b.handle_left, b.co, 1 if reto or liso else 6))
        loops.append(pts)
    obj.to_curve_clear()
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)
    # a altura da maiúscula: a do H da fonte (a palavra pode ter letra que desce)
    top, low = altura_maiuscula(fonte, inclina)
    k = alt / (top - low)
    u = [p[0] for q in loops for p in q]
    mid = (min(u) + max(u)) / 2
    loops = [[((x - mid) * k, (y - (top + low) / 2) * k) for x, y in q] for q in loops]
    partes = grupos([enxuga(q, tol * alt) for q in loops])
    # junta os pedaços na letra (o til e o acento em cima dela): pela posição, da esquerda para a direita
    letras = []
    for p in sorted(partes, key=lambda p: min(x for x, _ in p[0])):
        a, b = min(x for x, _ in p[0]), max(x for x, _ in p[0])
        cima = min(y for _, y in p[0]) > alt * .36
        if letras and cima:
            letras[-1]["partes"].append(p)
        else:
            letras.append({"partes": [p], "u": (a, b)})
    chars = [c for c in texto if c != " "]
    for i, q in enumerate(letras):
        q["ch"] = chars[i] if len(chars) == len(letras) else "?"
    return letras


_ALTURAS = {}


def altura_maiuscula(fonte, inclina=0.0):
    if fonte not in _ALTURAS:
        curve = bpy.data.curves.new("h", "FONT")
        curve.body, curve.font, curve.size = "H", _fonte(fonte), 1.0
        obj = bpy.data.objects.new("h", curve)
        bpy.context.scene.collection.objects.link(obj)
        done = obj.to_curve(bpy.context.evaluated_depsgraph_get())
        ys = [b.co.y for sp in done.splines for b in sp.bezier_points]
        _ALTURAS[fonte] = (max(ys), min(ys))
        obj.to_curve_clear()
        bpy.data.objects.remove(obj)
        bpy.data.curves.remove(curve)
    return _ALTURAS[fonte]


def limites(letras):
    pts = [p for q in letras for parte in q["partes"] for p in parte[0]]
    return min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)


def move(letras, i, du=0.0, dv=0.0, giro=0.0):
    """Sobe, desce ou gira (graus, em volta do meio dela) a letra i."""
    q = letras[i]
    cu = (q["u"][0] + q["u"][1]) / 2
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    q["partes"] = [[[(cu + du + (x - cu) * c - y * s, dv + (x - cu) * s + y * c) for x, y in laco] for laco in parte] for parte in q["partes"]]


def curva(letras, sobe):
    """O nome em arco: o meio `sobe` studs mais alto que as pontas (as letras acompanham a curva)."""
    a, b, _, _ = limites(letras)
    meia = (b - a) / 2
    for i, q in enumerate(letras):
        t = ((q["u"][0] + q["u"][1]) / 2) / meia
        move(letras, i, dv=sobe * (1 - t * t), giro=math.degrees(math.atan(-2 * sobe * t / meia)))


# ------------------------------------------------------------------------------------------------- a palavra inteira numa peça só
def mancha(lacos, gordura=0.0, escorre=None, tol=.06, px=22):
    """A união dos contornos [fora, furo...], engordada `gordura` studs e, com escorre = (du, dv), arrastada até lá (a sombra do pintor
    de placa): [[fora, furo...]...]. Feita numa imagem (as letras que se encostam viram uma peça só, sem uma malha dentro da outra)."""
    from PIL import Image, ImageDraw

    pts = [p for parte in lacos for p in parte[0]]
    du, dv = escorre or (0.0, 0.0)
    folga = gordura + .4
    u0, u1 = min(p[0] for p in pts) + min(du, 0) - folga, max(p[0] for p in pts) + max(du, 0) + folga
    v0, v1 = min(p[1] for p in pts) + min(dv, 0) - folga, max(p[1] for p in pts) + max(dv, 0) + folga
    fino = 3  # desenha 3 vezes maior e encolhe: a beirada fica macia e a linha do contorno sai no lugar certo
    k = px * fino
    w, h = int((u1 - u0) * k) + 1, int((v1 - v0) * k) + 1
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    passos = max(1, int(math.hypot(du, dv) / .06)) if escorre else 1

    def tela(p, t):
        return ((p[0] + du * t - u0) * k, (v1 - p[1] - dv * t) * k)

    for s in range(passos + 1 if escorre else 1):
        t = s / passos if escorre else 0.0
        for parte in lacos:
            # o furo só fica se a cópia inteira deixar: pinta a letra numa folha à parte e soma
            folha = Image.new("L", (w, h), 0)
            f = ImageDraw.Draw(folha)
            f.polygon([tela(p, t) for p in parte[0]], fill=255)
            for furo in parte[1:]:
                f.polygon([tela(p, t) for p in furo], fill=0)
            if gordura > 0:
                r = gordura * k
                for laco in parte:
                    q = [tela(p, t) for p in laco]
                    f.line(q + q[:1], fill=255, width=int(2 * r))
                    for x, y in q:
                        f.ellipse((x - r, y - r, x + r, y + r), fill=255)
            im.paste(255, (0, 0), folha)
    im = im.resize((max(2, w // fino), max(2, h // fino)), Image.BOX)
    a = np.asarray(im, dtype=np.float32) / 255.0
    esc_u, esc_v = w / k / a.shape[1], h / k / a.shape[0]
    lacos_px = _curvas_de_nivel(np.pad(a, 1))
    return grupos([enxuga([(u0 + (x - .5) * esc_u, v1 - (y - .5) * esc_v) for x, y in q], tol) for q in lacos_px if len(q) > 6])


def _curvas_de_nivel(a, nivel=.5):
    """Marching squares: os laços onde a imagem passa de `nivel` ((x, y) no meio dos pixels)."""
    cheio = a > nivel
    soma = cheio[:-1, :-1].astype(int) + cheio[:-1, 1:] + cheio[1:, :-1] + cheio[1:, 1:]
    liga = {}

    def corte(p, q):
        va, vb = a[p[1], p[0]], a[q[1], q[0]]
        t = (nivel - va) / (vb - va)
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)

    pontos = {}
    for y, x in zip(*np.nonzero((soma > 0) & (soma < 4))):
        x, y = int(x), int(y)
        c = [(x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1)]  # em volta, a partir do canto de cima
        on = [bool(cheio[p[1], p[0]]) for p in c]
        lados = []
        for i in range(4):
            p, q = c[i], c[(i + 1) % 4]
            if on[i] != on[(i + 1) % 4]:
                chave = (min(p, q), max(p, q))
                pontos[chave] = corte(*chave)
                lados.append((chave, on[i]))
        # liga a saída (de cheio para vazio) à entrada seguinte
        sai = [chave for chave, era in lados if era]
        entra = [chave for chave, era in lados if not era]
        if len(sai) == 1:
            liga[sai[0]] = entra[0]
        else:  # dois cantos opostos: separa
            for s in sai:
                i = next(i for i, (chave, era) in enumerate(lados) if chave == s)
                liga[s] = lados[(i - 1) % 4][0]
    out = []
    while liga:
        chave, prox = liga.popitem()
        laco = [pontos[chave]]
        while prox in liga:
            laco.append(pontos[prox])
            prox = liga.pop(prox)
        out.append(laco)
    return out


# ------------------------------------------------------------------------------------------------- formas
def junta(m, rotulo, cor, forma, matriz=None, material="", **kw):
    """Como o Model.add, sem recalcular o lado de fora: estas formas são abertas atrás e já nascem viradas para a frente."""
    tmp = bmesh.new()
    forma(tmp, **kw)
    if matriz is not None:
        bmesh.ops.transform(tmp, matrix=matriz, verts=tmp.verts)
    malha = bpy.data.meshes.new("tmp")
    tmp.to_mesh(malha)
    tmp.free()
    m.join(rotulo, cor, material, malha)


def shape_chapa(bm, parte, w0, w1, bisel=0.0, almofada=0, viva=True, escorre=(0.0, 0.0), so=None, costas=False):
    """[fora, furo...] de w0 (trás, aberto) a w1 (a cara). bisel: a beirada da cara chanfrada; almofada = n: a beirada redonda em n passos
    (a letra estufada). viva: a cara com a sombra só dela (sem listras); w0 = w1: só a cara (a sombra pintada). escorre = (du, dv): o pé da
    letra sai de lado (a grossura aparece de frente, como no logo). so = "lado" ou "cara": só essa parte, para pintar as duas de cores
    diferentes. costas: fecha atrás (a letra solta no ar, sem placa)."""
    niveis = [(0.0, w0)] if w1 > w0 else []
    if bisel > 0 and almofada:
        for k in range(almofada + 1):
            a = math.pi / 2 * k / almofada
            niveis.append((bisel * (1 - math.cos(a)), w1 - min(bisel, w1 - w0) * (1 - math.sin(a))))
    elif bisel > 0:
        niveis += [(0.0, w1 - min(bisel, (w1 - w0) * .8)), (bisel, w1)]
    else:
        niveis.append((0.0, w1))
    if len(niveis) > 1 and abs(niveis[0][1] - niveis[1][1]) < 1e-6:
        niveis.pop(0)
    if so == "lado":
        niveis = niveis[:2]
    elif so == "cara" and len(niveis) > 2:
        niveis = niveis[1:]
    pe = w1 > w0 and so != "cara"
    aneis = [[[bm.verts.new((u + escorre[0], v + escorre[1], w) if pe and i == 0 else (u, v, w)) for u, v in (encolhe(laco, d) if d > 1e-9 else laco)]
              for laco in parte] for i, (d, w) in enumerate(niveis)]
    for baixo, cima in zip(aneis, aneis[1:]):
        for a, b in zip(baixo, cima):
            n = len(a)
            for k in range(n):
                k2 = (k + 1) % n
                bm.faces.new((a[k], a[k2], b[k2], b[k]))
    if so != "lado":
        _tampa(bm, aneis[-1], 1)
    if costas:
        _tampa(bm, aneis[0], -1)
    if viva and len(aneis) > 1:
        borda = {frozenset((laco[k], laco[(k + 1) % len(laco)])) for laco in aneis[-1] for k in range(len(laco))}
        for e in bm.edges:
            if frozenset(e.verts) in borda:
                e.smooth = False


def _tampa(bm, lacos, lado):
    """Fecha [fora, furo...] com triângulos virados para a frente (lado = 1) ou para trás (-1)."""
    cara = [v for laco in lacos for v in laco]
    for tri in tessellate_polygon([[v.co.copy() for v in laco] for laco in lacos]):
        t = [cara[i] for i in tri]
        n = (t[1].co - t[0].co).cross(t[2].co - t[0].co)
        if n.length < 1e-9:
            continue
        try:
            bm.faces.new(t if n.z * lado > 0 else t[::-1])
        except ValueError:
            pass


def _cabe(parte, d):
    """O maior recuo até d em que nenhum contorno da letra se dobra sobre si."""
    for k in (1.0, .8, .6, .45, .3, .15):
        ok = True
        for laco in parte:
            novo = encolhe(laco, d * k)
            for (a, b), (c, e) in zip(zip(laco, laco[1:] + laco[:1]), zip(novo, novo[1:] + novo[:1])):
                if (b[0] - a[0]) * (e[0] - c[0]) + (b[1] - a[1]) * (e[1] - c[1]) <= 0:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return d * k
    return 0.0


# ------------------------------------------------------------------------------------------------- o nome
def escreve(texto, fonte, alt, pos=(0, 0), largura=None, espaco=1.0, inclina=0.0, tol=.014, arco=0.0, pulo=None, estica=1.0):
    """As letras no lugar (o meio da linha em pos), sem malha nenhuma: para juntar duas linhas numa borda só (contorno) antes de dar
    corpo a cada uma (corpo). Os números são os do nome()."""
    letras = palavra(texto, fonte, alt, espaco, tol, inclina)
    a, b, _, _ = limites(letras)
    k = min(1.0, largura / ((b - a) * estica)) if largura else 1.0
    if k < 1.0 or estica != 1.0:
        for q in letras:
            q["partes"] = [[[(x * k * estica, y * k) for x, y in laco] for laco in parte] for parte in q["partes"]]
            q["u"] = (q["u"][0] * k * estica, q["u"][1] * k * estica)
    if arco:
        curva(letras, arco)
    for i in range(len(letras)):
        if pulo:
            sobe, gira = pulo(i)
            move(letras, i, dv=sobe, giro=gira)
    for q in letras:
        q["partes"] = [[[(x + pos[0], y + pos[1]) for x, y in laco] for laco in parte] for parte in q["partes"]]
        q["u"] = (q["u"][0] + pos[0], q["u"][1] + pos[0])
    return letras


def lacos(letras):
    return [parte for q in letras for parte in q["partes"]]


def contorno(m, rotulo, letras, gordura, cor, w0, w1, lugar=OLHA_X, material="", tol=.045, bisel=0.0, costas=False, fura=True):
    """A borda: as letras todas engordadas `gordura` studs, numa peça só, de w0 a w1. fura=False: sem os buracos (a chapa recortada)."""
    for parte in mancha(lacos(letras), gordura, tol=tol):
        junta(m, rotulo, cor, shape_chapa, lugar, material, parte=parte if fura else parte[:1], w0=w0, w1=w1, bisel=bisel, costas=costas)


def corpo(m, rotulo, letras, cor, w0, fundo, bisel=.16, almofada=0, lado=None, escorre=(0.0, 0.0), lugar=OLHA_X, material="", cores=None,
          pinta=None, costas=False):
    """As letras com corpo, de w0 para a frente. lado: a cor da grossura (com escorre=(du, dv) ela aparece de frente, como no logo)."""
    for i, q in enumerate(letras):
        r, c, mat = rotulo, cores[i % len(cores)] if cores else cor, material
        if pinta:
            r, c, mat = pinta(i, q["ch"]) or (r, c, mat)
        for parte in q["partes"]:
            kw = {"parte": parte, "w0": w0, "w1": w0 + fundo, "bisel": _cabe(parte, bisel), "almofada": almofada, "viva": not almofada}
            if lado is None:
                junta(m, r, c, shape_chapa, lugar, mat, escorre=escorre, costas=costas, **kw)
            else:
                junta(m, r, lado, shape_chapa, lugar, "", escorre=escorre, so="lado", costas=costas, **kw)
                junta(m, r, c, shape_chapa, lugar, mat, so="cara", **kw)


def nome(m, rotulo, texto, fonte, alt, pos=(0, 0, 0), cor=(255, 200, 61), largura=None, fundo=.55, bisel=.16, almofada=0, borda=None,
         sombra=None, frente=OLHA_X, giro=0.0, material="", espaco=1.0, inclina=0.0, tol=.014, arco=0.0, pulo=None, cores=None, pinta=None,
         estica=1.0, lado=None, escorre=(0.0, 0.0), costas=False):
    """Escreve `texto` com o meio em pos (u, v, w) (w: a face da placa em que ele encosta). alt: a altura da maiúscula, em studs; largura: o
    máximo que o nome ocupa (passou disso, encolhe por igual). fundo: a grossura das letras; bisel: a beirada; almofada=2 ou 3: letra
    estufada. borda=(cor, quanto engorda[, grossura]); sombra=(cor, du, dv): escorrida para o lado, pintada na placa. arco: o meio do nome mais
    alto que as pontas. pulo(i): (sobe, gira) da letra i. cores: uma por letra, em roda. pinta(i, letra): (rótulo, cor, material) de uma
    letra diferente (a que pisca), ou None. lado, escorre e costas: os do corpo(). Devolve (u esquerda, u direita, v de baixo, v de cima) do
    nome, já no lugar."""
    letras = escreve(texto, fonte, alt, (0, 0), largura, espaco, inclina, tol, arco, pulo, estica)
    lugar = frente @ lp.place(pos, (0, 0, giro))
    w = 0.0
    if sombra:
        for parte in mancha(lacos(letras), borda[1] if borda else 0.0, (sombra[1], sombra[2]), tol=.05):
            junta(m, rotulo, sombra[0], shape_chapa, lugar, "", parte=parte, w0=.03, w1=.03)
        w = .05
    if borda:
        contorno(m, rotulo, letras, borda[1], borda[0], 0.0, w + (borda[2] if len(borda) > 2 else .3), lugar)
        w += borda[2] if len(borda) > 2 else .3
    corpo(m, rotulo, letras, cor, w, fundo, bisel, almofada, lado, escorre, lugar, material, cores, pinta, costas)
    a, b, c, d = limites(letras)
    return pos[0] + a, pos[0] + b, pos[1] + c, pos[1] + d


def idiomas(m, rotulo, textos, desenha):
    """Uma malha por idioma: textos = {"Pt": ..., "En": ...}; desenha(rotulo do idioma, texto) para cada um. Devolve o que cada um devolveu."""
    out = {}
    for lingua, texto in textos.items():
        m.separate(rotulo + lingua)
        out[lingua] = desenha(rotulo + lingua, texto)
    return out


# ------------------------------------------------------------------------------------------------- letra de traço (tubo de luz e tábua)
def volta(cu, cv, ru, rv, a0, a1, n):
    return [(cu + ru * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cv + rv * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# letra: (largura, traços) num quadro de 0 a 1 (v de 0 a 1); um traço fechado repete o primeiro ponto
TRACOS = {
    "A": (.82, [[(0, 0), (.42, 1), (.58, 1), (1, 0)], [(.2, .34), (.8, .34)]]),
    "B": (.72, [[(0, 0), (0, 1), (.55, 1), (.88, .88), (.88, .64), (.55, .53), (0, .53)], [(.55, .53), (1, .4), (1, .14), (.62, 0), (0, 0)]]),
    "C": (.76, [[(1, .82), (.76, .98), (.42, 1), (.1, .8), (0, .5), (.1, .2), (.42, 0), (.76, .02), (1, .18)]]),
    "D": (.78, [[(0, 0), (0, 1), (.5, 1), (.9, .78), (1, .5), (.9, .22), (.5, 0), (0, 0)]]),
    "E": (.62, [[(1, 1), (0, 1), (0, 0), (1, 0)], [(0, .52), (.8, .52)]]),
    "I": (.0, [[(0, 0), (0, 1)]]),
    "N": (.78, [[(0, 0), (0, 1), (1, 0), (1, 1)]]),
    "O": (.82, [volta(.5, .5, .5, .5, 90, 450, 10)]),
    "R": (.72, [[(0, 0), (0, 1), (.6, 1), (.95, .86), (.95, .62), (.6, .48), (0, .48)], [(.5, .48), (1, 0)]]),
    "S": (.7, [[(.96, .84), (.7, 1), (.3, 1), (.02, .82), (.08, .6), (.5, .5), (.92, .4), (1, .18), (.7, 0), (.3, 0), (.02, .16)]]),
    "T": (.74, [[(0, 1), (1, 1)], [(.5, 1), (.5, 0)]]),
    "Y": (.78, [[(0, 1), (.5, .5), (1, 1)], [(.5, .5), (.5, 0)]]),
}


def soletra(texto, alt, vao=.34, espaco=.5):
    """[(letra, u do começo, largura, traços)] com a palavra centrada em 0, em studs. vao: entre as letras; espaco: entre as palavras
    (partes da altura)."""
    u, out = 0.0, []
    for ch in texto:
        if ch == " ":
            u += alt * espaco
            continue
        w, tr = TRACOS[ch]
        out.append((ch, u, w * alt, [[(u + x * w * alt, (y - .5) * alt) for x, y in t] for t in tr]))
        u += w * alt + vao * alt
    meio = (u - vao * alt) / 2
    return [(ch, a - meio, w, [[(x - meio, y) for x, y in t] for t in tr]) for ch, a, w, tr in out]
