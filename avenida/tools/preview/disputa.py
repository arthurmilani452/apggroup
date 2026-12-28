#!/usr/bin/env python3
"""
Fotos e filme de estudo da DISPUTA (a coroa no telhado, o voo, o fio do gato na praça, o tênis de ouro) em cima do mapa da prévia.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/disputa.py mapa.json <pasta> <foto> [<foto> ...] [--tamanho=960x540] [--clock=22]     as fotos com esses nomes (veja FOTOS)
    python3 avenida/tools/preview/disputa.py mapa.json <pasta> --filme=<voo|fio> [--fps=24] [--tamanho=960x540]         um filme (.mp4)

As contas são as do jogo (disputa.luau pergunta ao Shared). É ESTUDO: a luz é a da prévia. A prova é no Roblox.
"""
import json
import math
import os
import re
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
LUNE = os.path.expanduser("~/.local/bin/lune")
PORTA_Z = -2  # o ponto Door de cada terreno (Anchors)


def pergunta(pedidos):
    """A resposta das regras de verdade, um pedido por linha: ("CrownRules", "Arc", ...)."""
    with tempfile.TemporaryDirectory() as tmp:
        a, b = os.path.join(tmp, "a.json"), os.path.join(tmp, "b.json")
        with open(a, "w", encoding="utf-8") as f:
            json.dump(pedidos, f)
        subprocess.run([LUNE, "run", "avenida/tools/preview/disputa", a, b], cwd=ROOT, check=True)
        with open(b, encoding="utf-8") as f:
            return json.load(f)


# ------------------------------------------------------------------ contas de lugar (12 números: a posição e o giro por linhas, como o CFrame)

def lugar(x=0, y=0, z=0, em_pe=0, deita=0, tomba=0):
    """CFrame.new(x, y, z) * Ry * Rx * Rz, em graus."""
    a, b, c = (math.radians(v) for v in (em_pe, deita, tomba))
    sa, ca, sb, cb, sc, cc = math.sin(a), math.cos(a), math.sin(b), math.cos(b), math.sin(c), math.cos(c)
    return [x, y, z, ca * cc + sa * sb * sc, -ca * sc + sa * sb * cc, sa * cb, cb * sc, cb * cc, -sb, -sa * cc + ca * sb * sc, sa * sc + ca * sb * cc, ca * cb]


def vezes(a, b):
    p = [a[i] + sum(a[3 + 3 * i + k] * b[k] for k in range(3)) for i in range(3)]
    return p + [sum(a[3 + 3 * i + k] * b[3 + 3 * k + j] for k in range(3)) for i in range(3) for j in range(3)]


def eixo(x, y, z, graus):
    """O giro de tantos graus em volta de um eixo."""
    n = math.sqrt(x * x + y * y + z * z) or 1
    x, y, z = x / n, y / n, z / n
    s, c = math.sin(math.radians(graus)), math.cos(math.radians(graus))
    t = 1 - c
    return [0, 0, 0, t * x * x + c, t * x * y - s * z, t * x * z + s * y, t * x * y + s * z, t * y * y + c, t * y * z - s * x, t * x * z - s * y, t * y * z + s * x, t * z * z + c]


def macio(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


class Mapa:
    def __init__(self, caminho):
        with open(caminho, encoding="utf-8") as f:
            data = json.load(f)
        self.caminho = caminho
        self.nivel = {b["index"]: b["house"] for b in data["bases"]}
        self.terreno = {}
        for m in data["marks"]["plots"]:
            (x, _, z), (fx, _, fz) = m["pos"], m["front"]
            self.terreno[int(m["name"][4:])] = [x, 0, z, fz, 0, fx, 0, 1, 0, -fx, 0, fz]  # +Z = a praça
        self.crown, self.look, self.tap, self.gato, self.tenis = (r[0] for r in pergunta([["Config", k] for k in ("Crown", "CrownLook", "Tap", "TapLook", "ShoeLook")]))
        self.esteira = {}  # terreno: o modelo da esteira dele, e o lugar dela
        for s in data["swaps"]:
            achou = re.match(r"Plot(\d)/Built/Treadmill/Esteira", s["model"])
            if achou:
                self.esteira[int(achou.group(1))] = s["name"], lugar(*s["pos"], s["yaw"])

    def pouso(self, n):
        """Onde a coroa fica no terreno n: (o pé no mundo, o tamanho, a frente { x, z })."""
        alto, z, tamanho = self.crown["Seat"][self.nivel[n] - 1]
        cf = vezes(self.terreno[n], lugar(0, alto, PORTA_Z + z))
        return cf[:3], tamanho, [cf[5], cf[11]]


def modelo(nome, cf, escala=1, **mais):
    return dict(name=nome, model="Disputa/" + nome, pos=cf[:3], rot=cf[3:], yaw=0, scale=escala, colors={}, alphas={}, moves=[], **mais)


def coroa_parada(mapa, n, giro=0, balanco=0):
    pe, tamanho, frente = mapa.pouso(n)
    return modelo("CoroaAvenida", lugar(pe[0], pe[1] + balanco, pe[2], math.degrees(math.atan2(-frente[0], -frente[1])) + giro), tamanho)


def voo(mapa, de, ate, instantes):
    """A coroa em cada instante do voo (o CrownFX.step), e a câmera de quem ganhou."""
    a, ta, fa = mapa.pouso(de)
    b, tb, fb = mapa.pouso(ate)
    r = pergunta([["CrownRules", "Fly", t] for t in instantes] + [["CrownRules", "Chase", a, b, fb, t] for t in instantes])
    n = len(instantes)
    voos, cams = r[:n], r[n:]
    arcos = pergunta([["CrownRules", "Arc", *a, *b, v[0]] for v in voos])
    dx, dz = b[0] - a[0], b[2] - a[2]
    longe = math.hypot(dx, dz)
    y0 = math.degrees(math.atan2(-fa[0], -fa[1]))
    gira = (math.degrees(math.atan2(-fb[0], -fb[1])) - y0) % 360 + 360 * mapa.look["Turns"]
    out = []
    for (u, achata, girou), (x, y, z), cam in zip(voos, arcos, cams):
        cf = vezes(vezes(lugar(x, y, z), eixo(dz / longe, 0, -dx / longe, mapa.look["Lean"] * math.sin(math.pi * u))), lugar(em_pe=y0 + gira * girou))
        escala = ta + (tb - ta) * girou
        largo = 1 / math.sqrt(achata)
        out.append(dict(cf=cf, escala=escala, estica=[largo, achata, largo], cam=cam, u=u))
    return out


# ------------------------------------------------------------------ o tênis de ouro

def asas(graus):
    return [dict(label=r, cf=cf) for r, cf in pergunta([["ShoeActs", "Wings", graus]])[0][0].items()]


def pouso_do_tenis(mapa, n):
    """Onde a sola dele fica na esteira do terreno n, e para onde o bico olha (graus)."""
    nome, cf = mapa.esteira[n]
    x, y = pergunta([["ShoeActs", "Perch", nome]])[0]
    return vezes(cf, lugar(x, y, 0))[:3], math.degrees(math.atan2(cf[5], cf[11]))


def tenis_parado(mapa, n, t=0.0):
    (x, y, z), vira = pouso_do_tenis(mapa, n)
    r = pergunta([["ShoeActs", "Rest", t]])[0][0]
    return dict(modelo("TenisAsa", lugar(x, y + r["Up"], z, vira + r["Yaw"]), mapa.tenis["Size"]), moves=asas(r["Wing"]))


def tenis_voando(mapa, de, ate, t):
    (a, va), (b, vb) = pouso_do_tenis(mapa, de), pouso_do_tenis(mapa, ate)
    calmo = pergunta([["ShoeActs", "Rest", 0]])[0][0]["Yaw"]
    f = pergunta([["ShoeActs", "Fly", t, [*a, va + calmo], [*b, vb + calmo]]])[0][0]
    return dict(modelo("TenisAsa", lugar(f["X"], f["Y"], f["Z"], f["Yaw"], f["Pitch"]), mapa.tenis["Size"]), moves=asas(f["Wing"]))


def pegadas(mapa, de, ate, quantas):
    """As últimas pegadas de quem andou de `de` até `ate` (pontos { x, z }), a mais nova perto do fim."""
    p, longe = mapa.tenis["Print"], math.dist(de, ate)
    dx, dz = (ate[0] - de[0]) / longe, (ate[1] - de[1]) / longe
    out = []
    for k in range(quantas):
        s, pe = longe - 0.6 - k * p["Every"], 1 if k % 2 else -1
        x, z = de[0] + dx * s - dz * p["Side"] * pe, de[1] + dz * s + dx * p["Side"] * pe
        out.append(modelo("PegadaOuro", lugar(x, chao(mapa, x, z) + 0.03, z, math.degrees(math.atan2(-dx, -dz))), p["Size"]))
    return out


# ------------------------------------------------------------------ o fio do gato

LARANJA = 0xFF7A1A


def chao(mapa, x, z):
    """A altura do que se pisa em (x, z): as mesmas do gerador (builder/plaza.py e world.build_plot). No jogo quem acha é o raio da tela."""
    r = math.hypot(x, z)
    if r < 45:
        return next(y for raio, y in ((15, 0.30), (31, 0.25), (41.8, 0.20), (43.2, 0.15), (45, 0.10)) if r < raio)
    for cf in mapa.terreno.values():
        dx, dz = x - cf[0], z - cf[2]
        u, w = dx * cf[3] + dz * cf[9], dx * cf[5] + dz * cf[11]
        if abs(u) < 30 and -35 < w < 35:
            return 0.20 if (abs(u) < 4 and -1 < w) or (abs(u) < 15 and w < -2) else 0.10
        if abs(u) < 4.72 and 35 <= w < 116:
            return 0.29 if abs(u) > 4.02 else 0.10
    return 0.0


class Fio:
    """O fio do gato da casa `de` até a casa `ate`, como a tela monta: os pontos (com a altura do chão), os pedaços retos e o lugar a `s` studs."""

    def __init__(self, mapa, de, ate, leve=False):
        W = self.W = mapa.tap["Wire"]
        self.r = W["Radius"]
        a, b = (dict(X=t[0], Z=t[2], Fx=t[5], Fz=t[11]) for t in (mapa.terreno[de], mapa.terreno[ate]))
        self.rota = pergunta([["TapRules", "Route", a, b, mapa.nivel[de], de]])[0][0]
        self.pontos = [[p["X"], chao(mapa, p["X"], p["Z"]) + self.r if p["Floor"] else p["Y"], p["Z"]] for p in self.rota["Points"]]
        self.pedacos = pergunta([["TapRules", "Pieces", self.pontos, W["Loose"][1 if leve else 0], W["Piece"]]])[0][0]
        self.comprido = self.rota["Length"]

    def lugar(self, s):
        """O CFrame a `s` studs do começo, com o -Z para onde o dinheiro anda."""
        passo = self.W["Step"]
        i = max(0, min(int(s / passo), len(self.pontos) - 2))
        a, b = self.pontos[i], self.pontos[i + 1]
        k = max(0, min(1, (s - i * passo) / passo))
        return olhando([a[n] + (b[n] - a[n]) * k for n in range(3)], [b[n] - a[n] for n in range(3)])

    def partes(self, ate=None):
        """Os cilindros, do começo até `ate` studs (nil = o fio inteiro)."""
        out, fim, antes = [], (self.comprido if ate is None else ate) / self.W["Step"] + 1, None
        for i, j in self.pedacos:
            if i < fim:
                a, b = self.pontos[i - 1], self.pontos[min(j, int(math.ceil(fim))) - 1]
                rumo = [(q - p) / math.dist(a, b) for p, q in zip(a, b)]
                if antes and sum(p * q for p, q in zip(antes, rumo)) < math.cos(math.radians(self.W["Knee"])):
                    out.append([0, *a, 1, 0, 0, 0, 1, 0, 0, 0, 1, *[2.08 * self.r] * 3, LARANJA, "SmoothPlastic", 0.0, 0])
                out += cano(a, b, self.r, LARANJA)
                antes = rumo
        return out


def olhando(p, d):
    """CFrame.lookAt(p, p + d), com o Y para cima."""
    n = math.sqrt(sum(v * v for v in d)) or 1
    z = [-v / n for v in d]
    x = [z[2], 0, -z[0]] if abs(z[1]) < 0.999 else [1, 0, 0]
    m = math.sqrt(sum(v * v for v in x))
    x = [v / m for v in x]
    y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]]
    return list(p) + [x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]]


def cano(a, b, r, cor):
    """Um pedaço de fio: o cilindro do Roblox (o comprido é o X dele), com um tico a mais em cada ponta para não abrir fresta na curva."""
    cf = vezes(olhando([(p + q) / 2 for p, q in zip(a, b)], [q - p for p, q in zip(a, b)]), lugar(em_pe=90))
    longo = math.dist(a, b) + r * 0.5
    return [[2, *cf, longo, 2 * r, 2 * r, cor, "SmoothPlastic", 0.0, 0]]


def na_casa(mapa, n, x, y, z):
    """Um ponto da frente da casa `n` (o +z sai da parede), com a frente dos modelos (-Z) para fora."""
    return vezes(mapa.terreno[n], vezes(lugar(x, y, PORTA_Z + z), lugar(em_pe=180)))


def gato_ligado(mapa, de, ate, notas=True):
    """A caixinha na parede da casa `de`, o fio, as notinhas e a patinha na parede da casa `ate`: (partes, modelos)."""
    fio = Fio(mapa, de, ate)
    x, y = mapa.tap["Box"][mapa.nivel[de] - 1]
    px, py = fio.W["In"]
    pecas = [modelo("CaixaGato", na_casa(mapa, de, x, y, 0)), modelo("PataGato", na_casa(mapa, ate, px, py + 0.2, 0))]
    if notas:
        pecas += [modelo("NotaFio", fio.lugar(s)) for s in range(14, int(fio.comprido) - 6, 40)]
    return fio.partes(), pecas


# ------------------------------------------------------------------ o gatinho em movimento (as poses são as do TapActs)

RABO = ("Rabo",)
CARA = ("Cabeca", "Queixo", "Pisca", "Astuto")


def bicho(cf, pose, k=1.0, so=None, sem=()):
    """O gatinho naquela pose, com o chão dele em `cf`; so = só esses rótulos aparecem (a cabeça na caixinha), sem = os que não."""
    moves = pergunta([["TapActs", "Moves", pose]])[0][0]
    p = modelo("GatoMaquina", cf, k)
    p["alphas"] = {r: 1 for r, m in moves.items() if m is False or (so and r not in so) or r in sem}
    p["moves"] = [dict(label=r, cf=m) for r, m in moves.items() if m]
    return p


def caixinha(mapa, n, porta=0):
    """A caixinha na parede da casa `n`, com a porta aberta `porta` graus: (o quadro dela, o modelo)."""
    x, y = mapa.tap["Box"][mapa.nivel[n] - 1]
    cf = na_casa(mapa, n, x, y, 0)
    caixa = modelo("CaixaGato", cf)
    if porta:
        caixa["moves"] = [dict(label="Porta", cf=vezes(vezes(lugar(1.06, 0, -0.68), lugar(em_pe=-porta)), lugar(-1.06, 0, 0.68)))]
    return cf, caixa


def espia(mapa, n, t, medo=0, puxao=0):
    """A caixinha com o gatinho dentro, a t segundos de ele chegar."""
    cf, caixa = caixinha(mapa, n)
    fora, pose = pergunta([["TapActs", "Peek", t, medo, puxao]])[0]
    toca = pergunta([["TapActs", "Hole", fora]])[0][0]
    return [caixa, bicho(vezes(cf, toca), pose, mapa.gato["HeadScale"], so=CARA)]


def bueiro(mapa, n, abre, tamanho):
    """O bueiro da fuga no caminho da casa `n`: (partes, modelos). abre = a tampa, de 0 a 1."""
    x, z, k = mapa.gato["Escape"]["Hole"]
    k *= tamanho
    cf = vezes(mapa.terreno[n], lugar(x, 0, z))
    cf[1] = chao(mapa, cf[0], cf[2])
    tampa = lugar(pergunta([["TapActs", "Slide"]])[0][0] * abre, 0.13 * min(1, abre * 6), 0, em_pe=80 * abre)
    m = modelo("RuaBueiro", cf, k)
    m["moves"] = [dict(label=r, cf=tampa) for r in ("Aro", "Tampa", "Relevo", "Moeda")]
    if abre < 0.03:
        return [], [m]
    return [[2, *vezes(cf, lugar(0, y * k, 0, tomba=90)), 0.06 * k, 2 * r * k, 2 * r * k, cor, tinta, 0.0, 0]
            for y, r, cor, tinta in ((0.03, 1.34, 0x30384E, "SmoothPlastic"), (0.036, 1.13, 0x05060C, "Neon"))], [m]


def fuga(mapa, n, t, olhar=180):
    """A fuga a t segundos de arrancarem o fio na casa `n`: (partes, modelos)."""
    x, y = mapa.tap["Box"][mapa.nivel[n] - 1]
    p = pergunta([["TapActs", "Escape", t, [x, y], olhar]])[0][0]
    partes, pecas = bueiro(mapa, n, p["Lid"], p["Pit"]) if p["Pit"] > 0.03 else ([], [])
    _, caixa = caixinha(mapa, n, p["Door"])
    cf = vezes(mapa.terreno[n], lugar(p["X"], 0, p["Z"], em_pe=p["Yaw"]))
    cf[1] = chao(mapa, cf[0], cf[2]) + p["High"]
    return partes, pecas + [caixa, bicho(cf, p["Pose"], p["Scale"], so=CARA if p["Beat"] == "box" else None)]


def na_maquina(gato, quadro_, fase, t, chao_=0.0):
    """O gatinho mordendo a máquina `fase`, cujo quadro é `quadro_` (o Anchor dela no salão): (partes do rabo-fio, modelo)."""
    x, y, z, vira = gato["Bite"][fase - 1]
    raiz, pose = pergunta([["TapActs", "Bite", t, y]])[0]
    cf = vezes(vezes(quadro_, lugar(x, chao_, z, em_pe=180 + vira)), raiz)
    k = gato["Size"]
    pontos = pergunta([["TapActs", "Cord", cf, pose, quadro_]])[0][0]
    partes = [linha for a, b in zip(pontos, pontos[1:]) for linha in cano(a, b, gato["Cord"]["Radius"], LARANJA)]
    return partes, bicho(cf, pose, k, sem=RABO)


def estouro(tipo, onde, frente, t, semente=3):
    """As partículas de um FX.Puff (`tipo` = a tabela do Config) t segundos depois do estouro, saindo de `onde` para o lado `frente`."""
    if not 0 <= t < tipo["Life"]:
        return []
    rnd, k, out = random.Random(semente), t / tipo["Life"], []
    base = olhando(onde, frente)
    for _ in range(tipo["Count"]):
        a, b = (math.radians(tipo["Spread"] * (2 * rnd.random() - 1)) for _ in range(2))
        rumo = vezes([0, 0, 0, *base[3:]], lugar(em_pe=math.degrees(a), deita=math.degrees(b)))
        anda = tipo["Speed"] * (0.75 + 0.5 * rnd.random()) * (1 - math.exp(-tipo.get("Drag", 0) * t)) / (tipo.get("Drag", 0) or 1) if tipo.get("Drag") else tipo["Speed"] * t
        p = [onde[i] - rumo[3 + 3 * i + 2] * anda for i in range(3)]
        p[1] += tipo.get("Rise", 0) * t * t / 2
        size = tipo["Size"][0] + (tipo["Size"][1] - tipo["Size"][0]) * k
        size *= 0.45 if "sparkles" in tipo["Texture"] else 1  # a do Roblox é uma estrelinha; aqui é uma bola cheia
        out.append(dict(at=p, size=max(0.02, size), color="%02X%02X%02X" % tuple(tipo["Color"]), alpha=(1 - tipo["Alpha"]) * (1 - k * k), glow=tipo["Glow"] > 0.5))
    return out


def rastro(mapa, de, ate, t, semente=5):
    """O rastro de ouro do voo aos t segundos dele: as faíscas que a coroa foi soltando (o emissor do CrownFX), cada uma onde nasceu."""
    tipo, por_s, voa = mapa.look["Spark"], mapa.look["Trail"]["Rate"], mapa.crown["Fly"]
    quando = [k / por_s for k in range(int(min(t, voa) * por_s) + 1) if t - k / por_s < tipo["Life"][1]]
    out = []
    for te, v in zip(quando, voo(mapa, de, ate, quando) if quando else []):
        rnd = random.Random(semente * 1000 + round(te * por_s))
        vida = tipo["Life"][0] + (tipo["Life"][1] - tipo["Life"][0]) * rnd.random()
        k = (t - te) / vida
        if not (0 < v["u"] < 1 and k < 1):
            continue
        meio = vezes(v["cf"], lugar(0, 4.4 * v["escala"], 0))
        caixa = [(rnd.random() - 0.5) * lado for lado in (11, 8, 11)]
        face = rnd.randrange(3)  # nascem na casca da caixa em volta dela
        caixa[face] = math.copysign((11, 8, 11)[face] / 2, caixa[face])
        anda = (tipo["Speed"][0] + (tipo["Speed"][1] - tipo["Speed"][0]) * rnd.random()) * (t - te)
        ponto = [meio[i] + caixa[i] + (math.copysign(anda, caixa[i]) if i == face else 0) for i in range(3)]
        size = mapa.look["Trail"]["Size"] * (k / 0.35 if k < 0.35 else (1 - k) / 0.65)
        cor = [a + (b - a) * k for a, b in zip(tipo["Color"], tipo["Deep"])]
        out.append(dict(at=ponto, size=max(0.05, size * 0.6), color="%02X%02X%02X" % tuple(round(c) for c in cor), alpha=1, glow=False))
    return out


# ------------------------------------------------------------------ as fotos

FOTOS = {}


def foto(nome):
    def guarda(f):
        FOTOS[nome] = f
        return f
    return guarda


def quadro(pos, look, fov=60, swaps=(), parts=(), **mais):
    return dict(pos=list(pos), look=list(look), fov=fov, roll=0, zone=0, parts=list(parts), swaps=list(swaps), lights=[], texts=[], cones=[], spots=[], puffs=[], **mais)


def da_praca(m, n, raio, lado, alto, olha, fov):
    """Da praça para a casa `n`: a câmera a `raio` do meio da praça, `lado` studs para o lado do caminho dela."""
    pe, _, f = m.pouso(n)
    r = math.hypot(pe[0], pe[2])
    return quadro([-f[0] * raio + lado * f[1], alto, -f[1] * raio - lado * f[0]], [-f[0] * r, olha, -f[1] * r], fov, [coroa_parada(m, n, 14)])


@foto("coroa_praca")
def _(m):
    """Da praça, do lado do chafariz, a mansão com a coroa."""
    return da_praca(m, 4, 35, -4, 6.5, 17, 36)


@foto("coroa_praca2")
def _(m):
    return da_praca(m, 4, 72, 5, 6.5, 19, 48)


@foto("coroa_praca3")
def _(m):
    return da_praca(m, 7, 30, 9, 8, 15, 44)


@foto("coroa_nasce")
def _(m):
    """De onde a pessoa nasce, com a lente do jogo: a coroa se acha sem placa?"""
    pe, _, _ = m.pouso(4)
    return quadro([18, 8, 34], [pe[0], 10, pe[2]], 70, [coroa_parada(m, 4, 14)])


for _n in range(1, 8):
    def _casa(m, n=_n):
        pe, _, frente = m.pouso(n)
        return quadro([pe[0] + frente[0] * 44 + 16 * frente[1], 9, pe[2] + frente[1] * 44 - 16 * frente[0]], [pe[0], pe[1] - 3, pe[2]], 60, [coroa_parada(m, n, 10)])
    FOTOS[f"coroa_casa{_n}"] = _casa


@foto("coroa_lado")
def _(m):
    """De lado, para ver a folga entre o pé dela e a chaminé da casa 4."""
    pe, _, frente = m.pouso(4)
    return quadro([pe[0] + 46 * frente[1], pe[1] + 2, pe[2] - 46 * frente[0]], [pe[0], pe[1], pe[2]], 50, [coroa_parada(m, 4)])


def ladrao(x, y, z, para, pose=None):
    """O ladrão de estudo (o da cena de abertura) em pé em (x, y, z), olhando para o ponto `para`: as pecas dele e o lugar da cabeça."""
    import abertura
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        medidas = json.load(f)["parts"]
    with tempfile.TemporaryDirectory() as tmp:
        partes = abertura.lune("poses.luau", [{"base": pose or abertura.STAND}], tmp)[0]["parts"]
    base = lugar(x, y + abertura.HIP, z, math.degrees(math.atan2(x - para[0], z - para[1])))
    return abertura.body(dict(who="Robber", bare=False), base, partes, medidas)[0], vezes(base, partes["Head"])


@foto("coroa_cabeca")
def _(m):
    """A coroinha na cabeça de quem está com a coroa, no quintal dele, com a grande atrás no telhado."""
    pe, _, f = m.pouso(3)
    chao = [pe[0] + f[0] * 34, 0.1, pe[2] + f[1] * 34]
    corpo, cabeca = ladrao(*chao, [chao[0] + 20 * f[0] + 7 * f[1], chao[2] + 20 * f[1] - 7 * f[0]])
    cf = vezes(vezes(cabeca, lugar(0, 0.91 - 0.14, 0)), lugar(tomba=7))
    olho = [chao[0] + 8.2 * f[0] + 2.2 * f[1], 5.0, chao[2] + 8.2 * f[1] - 2.2 * f[0]]
    return quadro(olho, [chao[0] - 1.4 * f[1], 6.3, chao[2] + 1.4 * f[0]], 58, [coroa_parada(m, 3, 10), modelo("CoroaCabeca", cf)], corpo)


@foto("voo_praca")
def _(m):
    """O meio do voo, visto da praça."""
    v = voo(m, 2, 6, [1.35])[0]
    x, y, z = v["cf"][:3]
    return quadro([26, 6, 26], [x, y - 8, z], 62, [modelo("CoroaAvenida", v["cf"], v["escala"])])


@foto("voo_rastro")
def _(m):
    """A coroa trocando de telhado por cima da praça, com o rastro de ouro atrás."""
    t = 1.62
    v = voo(m, 2, 5, [t])[0]
    return dict(quadro([-66, 5.5, 12], [-122, 30, 34], 64, [modelo("CoroaAvenida", v["cf"], v["escala"])]), puffs=rastro(m, 2, 5, t))


def no_terreno(m, n, x, y, z):
    """Um ponto do terreno `n` no mundo (o +z vai para a praça)."""
    return vezes(m.terreno[n], lugar(x, y, z))[:3]


@foto("gato_praca")
def _(m):
    """O fio atravessando a praça, com as notinhas dentro, pela câmera de quem anda por ali."""
    partes, pecas = gato_ligado(m, 1, 4)
    return quadro([8.5, 4.6, 43.5], [-8, 1, 28], 60, pecas, partes)


@foto("gato_nota")
def _(m):
    """A notinha correndo dentro do fio, de perto."""
    partes, pecas = gato_ligado(m, 1, 4)
    f = Fio(m, 1, 4).lugar(94)
    return quadro(vezes(f, lugar(2.6, 2.3, -3.6))[:3], f[:3], 42, pecas, partes)


@foto("gato_caixa")
def _(m):
    """O gatinho espiando da caixinha, na parede da casa, com o fio saindo do lado."""
    partes, pecas = gato_ligado(m, 5, 2)
    x, y = m.tap["Box"][m.nivel[5] - 1]
    return quadro(no_terreno(m, 5, x - 4.1, y + 0.75, 2.6), no_terreno(m, 5, x + 0.05, y + 0.2, PORTA_Z), 44, pecas[1:] + espia(m, 5, 1.65), partes)


@foto("gato_pulo")
def _(m):
    """Arrancaram o fio: a porta abre, solta faísca e ele pula."""
    partes, pecas = fuga(m, 5, 0.36, 200)
    x, y = m.tap["Box"][m.nivel[5] - 1]
    faiscas = estouro(m.gato["Spark"], no_terreno(m, 5, x, y + m.gato["HoleUp"], PORTA_Z + 1), [m.terreno[5][5], 0, m.terreno[5][11]], 0.2)
    return dict(quadro(no_terreno(m, 5, -9.2, 2.6, 8.2), no_terreno(m, 5, -4.9, 3.7, 0.6), 50, pecas, partes), puffs=faiscas)


@foto("gato_corre")
def _(m):
    """A corrida em volta do bueiro aberto, da altura dele."""
    partes, pecas = fuga(m, 5, 2.32, 200)
    return quadro(no_terreno(m, 5, 3.2, 2.0, 16.6), no_terreno(m, 5, 0.4, 1.7, 5), 50, pecas, partes)


@foto("tenis_praca")
def _(m):
    """O tênis em cima da esteira de quem corre mais, da praça; e quem está com ele vem andando, com as pegadas douradas atrás."""
    de, ate = no_terreno(m, 5, 15.5, 0, 66.5), no_terreno(m, 5, 0.6, 0, 71.5)
    corpo, _ = ladrao(ate[0], chao(m, ate[0], ate[2]), ate[2], no_terreno(m, 5, -9, 0, 80)[::2])
    return quadro(no_terreno(m, 5, 2.5, 8.6, 89), no_terreno(m, 5, 8.2, 6.9, 54), 54, [tenis_parado(m, 5, 6.2)] + pegadas(m, de[::2], ate[::2], 5), corpo)


@foto("tenis_corre")
def _(m):
    """O que vê quem está correndo na esteira (a câmera do TreadmillFX)."""
    _, cf = m.esteira[5]
    return quadro(vezes(cf, lugar(14.6, 9.6, 0))[:3], vezes(cf, lugar(-5, 7.5, 0))[:3], 60, [tenis_parado(m, 5, 1)])


@foto("tenis_voa")
def _(m):
    """O tênis passando de uma esteira para outra, por cima da praça."""
    t = tenis_voando(m, 3, 6, 1.0)
    x, y, z = t["pos"]
    return quadro([x + 13, y - 9, z + 15], [x - 3, y - 1, z - 3], 55, [t])


for _n in range(1, 8):
    def _esteira(m, n=_n):
        return quadro(no_terreno(m, n, 8, 11, 90), no_terreno(m, n, 17.4, 11, 53.5), 42, [tenis_parado(m, n, 1)])
    FOTOS[f"tenis_casa{_n}"] = _esteira


def main(argv):
    opcoes = {a.split("=")[0]: a.partition("=")[2] for a in argv if a.startswith("--")}
    nomes = [a for a in argv if not a.startswith("--")]
    mapa, pasta = Mapa(nomes[0]), nomes[1]
    os.makedirs(pasta, exist_ok=True)
    tamanho = opcoes.get("--tamanho", "960x540")
    quadros = [dict(FOTOS[n](mapa), name=n) for n in nomes[2:]]
    with tempfile.TemporaryDirectory() as tmp:
        arquivo = os.path.join(tmp, "quadros.json")
        with open(arquivo, "w", encoding="utf-8") as f:
            json.dump(quadros, f)
        extra = ["--clock=" + opcoes["--clock"]] if "--clock" in opcoes else []
        subprocess.run(["nice", "-n", "5", "node", os.path.join(HERE, "render.mjs"), mapa.caminho, pasta, "--tamanho=" + tamanho, "--quadros=" + arquivo, *extra], check=True)


if __name__ == "__main__":
    main(sys.argv[1:])
