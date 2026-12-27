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
        self.crown, self.look = (r[0] for r in pergunta([["Config", "Crown"], ["Config", "CrownLook"]]))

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


# ------------------------------------------------------------------ as fotos

FOTOS = {}


def foto(nome):
    def guarda(f):
        FOTOS[nome] = f
        return f
    return guarda


def quadro(pos, look, fov=60, swaps=(), parts=(), **mais):
    return dict(pos=list(pos), look=list(look), fov=fov, roll=0, zone=0, parts=list(parts), swaps=list(swaps), lights=[], texts=[], cones=[], spots=[], puffs=[], **mais)


@foto("coroa_praca")
def _(m):
    """Da praça, do lado do chafariz, a mansão com a coroa."""
    pe, _, frente = m.pouso(4)
    return quadro([pe[0] + frente[0] * 128 + 12 * frente[1], 7.5, pe[2] + frente[1] * 128 - 12 * frente[0]], [pe[0], 17, pe[2]], 40, [coroa_parada(m, 4, 14)])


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


@foto("voo_praca")
def _(m):
    """O meio do voo, visto da praça."""
    v = voo(m, 2, 6, [1.35])[0]
    x, y, z = v["cf"][:3]
    return quadro([26, 6, 26], [x, y - 8, z], 62, [modelo("CoroaAvenida", v["cf"], v["escala"])])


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
