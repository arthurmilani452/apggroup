"""As imagens da tela de carregamento: a foto do letreiro da praça, com as letras apagadas, e as letras acesas uma por uma.

O carregamento (src/ReplicatedFirst) mostra a foto e acende uma letra de cada vez; a cena de abertura começa na mesma câmera, então a foto vira o jogo
sem corte. As fotos vêm em pares (letras apagadas e acesas, o resto igual), da câmera CAMERA e com o tamanho FOTO:
    entrada_<pt|en>_<apagado|aceso>_<normal|neve>.png
Este arquivo corta cada par em três imagens de até 1024 px e escreve onde fica cada letra (src/ReplicatedFirst/LoadingLetters.luau):
    entrada_<pt|en>_<normal|neve>_1.png e _2.png   as duas metades da foto apagada (com 2 px repetidos, para não aparecer emenda)
    entrada_<pt|en>_letras.png                      as letras acesas, soltas, com fundo transparente

    python3 art/capa/entrada.py <pasta das fotos> <pasta de saída> [--letras=letras.json]     (rode de avenida/)
O contorno de cada letra sai do próprio modelo (art/blender/out/ArcoBairro.fbx, pelo Blender): nada é marcado à mão.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..", "..")
FBX = os.path.join(RAIZ, "art", "blender", "out", "ArcoBairro.fbx")
FOTO = (2046, 876)  # o tamanho da foto inteira; cada metade tem 1024
CAMERA = {"pos": (10, 3.4, -3.5), "alvo": (46, 19.5, 0.6), "lente": 70}  # a mesma da primeira chave do quadro "letreiro" (Config.Opening)
LUGAR = (47.0, -0.15, 0.0)  # o letreiro no mapa (builder/placas.py) e o tamanho dele
ESCALA = 37 / 26
FRENTES = {"FFD438": 0, "FFFAF0": 1}  # a cor da frente das letras de cada linha: "ROUBE A" em cima, "AVENIDA" embaixo
LADOS = {"E26818": 0, "E23E3A": 1}
ATLAS = (1024, 512)
LINGUAS = {"pt": "NomePt", "en": "NomeEn"}


def letras_do_modelo(fbx=FBX):
    """{ língua: [ { linha, tris: [((x, y, z) no mapa) x3, ...] }, ... ] }, da esquerda para a direita, a linha de cima primeiro."""
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx)
    soltas = {lang: [] for lang in LINGUAS}
    for o in bpy.context.scene.objects:
        rotulo, _, cor = o.name.partition("_")
        lang = next((k for k, v in LINGUAS.items() if v == rotulo), None)
        if o.type != "MESH" or not lang or cor not in {**FRENTES, **LADOS}:
            continue
        me = o.data
        me.calc_loop_triangles()
        pai = list(range(len(me.vertices)))

        def raiz(a):
            while pai[a] != a:
                pai[a] = pai[pai[a]]
                a = pai[a]
            return a

        junto = {}
        for v in me.vertices:  # o FBX repete os vértices nas quinas vivas: o mesmo lugar é o mesmo ponto
            k = tuple(round(c, 5) for c in v.co)
            pai[raiz(v.index)] = raiz(junto.setdefault(k, v.index))
        for t in me.loop_triangles:
            a, b, c = (raiz(i) for i in t.vertices)
            pai[a] = pai[b] = pai[c] = max(a, b, c)
        pontos = [(LUGAR[0] - p.x * 100 * ESCALA, LUGAR[1] + p.z * 100 * ESCALA, LUGAR[2] + p.y * 100 * ESCALA) for p in (o.matrix_world @ v.co for v in me.vertices)]
        grupos = {}
        for t in me.loop_triangles:
            grupos.setdefault(raiz(t.vertices[0]), []).append([pontos[i] for i in t.vertices])
        for tris in grupos.values():
            soltas[lang].append({"frente": cor in FRENTES, "linha": {**FRENTES, **LADOS}[cor], "tris": tris})
    fora = {}
    for lang, pecas in soltas.items():
        meio = lambda p: sum(v[2] for t in p["tris"] for v in t) / (3 * len(p["tris"]))
        frentes = sorted((p for p in pecas if p["frente"]), key=lambda p: (p["linha"], meio(p)))
        letras = [{"linha": p["linha"], "tris": list(p["tris"]), "meio": meio(p), "z": (min(v[2] for t in p["tris"] for v in t), max(v[2] for t in p["tris"] for v in t))} for p in frentes]
        for p in pecas:
            # o SUBURB e o BAIRRO da placa têm a mesma cor do lado: só entra o que está na altura das letras grandes
            if p["frente"] or max(v[1] for t in p["tris"] for v in t) < 25:
                continue
            perto = min((c for c in letras if c["linha"] == p["linha"]), key=lambda c: abs(c["meio"] - meio(p)))
            perto["tris"] += p["tris"]
        fora[lang] = [{"linha": c["linha"], "tris": c["tris"]} for c in letras]
    return fora


def projeta(p, cam=CAMERA, foto=FOTO):
    """Onde um ponto do mapa cai na foto (px)."""
    e, a = np.array(cam["pos"], float), np.array(cam["alvo"], float)
    f = (a - e) / np.linalg.norm(a - e)
    r = np.cross(f, (0, 1, 0))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    d = np.array(p, float) - e
    foco = foto[1] / 2 / math.tan(math.radians(cam["lente"] / 2))
    z = d @ f
    return foto[0] / 2 + foco * (d @ r) / z, foto[1] / 2 - foco * (d @ u) / z


def borra(m, raio):
    """O borrão gaussiano de uma matriz, com numpy."""
    n = int(raio * 3)
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / raio) ** 2)
    k /= k.sum()
    f = np.apply_along_axis(lambda v: np.convolve(v, k, "same"), 0, m)
    return np.apply_along_axis(lambda v: np.convolve(v, k, "same"), 1, f)


def suave(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def separa(apagado, aceso, letras):
    """As letras acesas, uma por uma: [(imagem RGBA, x, y)] na foto. A luz em volta de cada uma vai junto, dividida com as vizinhas."""
    a, b = np.asarray(apagado, float) / 255, np.asarray(aceso, float) / 255
    mudou = np.abs(b - a).max(axis=2)
    pontos = [[projeta(v) for v in t] for c in letras for t in c["tris"]]
    x0, x1 = min(p[0] for t in pontos for p in t) - 70, max(p[0] for t in pontos for p in t) + 70
    y0, y1 = min(p[1] for t in pontos for p in t) - 70, max(p[1] for t in pontos for p in t) + 70
    x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(FOTO[0], int(x1)), min(FOTO[1], int(y1))
    pesos = []
    for c in letras:
        m = Image.new("L", (x1 - x0, y1 - y0), 0)
        d = ImageDraw.Draw(m)
        for t in c["tris"]:
            d.polygon([(px - x0, py - y0) for px, py in (projeta(v) for v in t)], fill=255)
        dentro = np.asarray(m, float) / 255
        pesos.append(borra(dentro, 4) * 4 + borra(dentro, 13) + borra(dentro, 34) * 0.3 + 1e-7)
    soma = sum(p ** 4 for p in pesos)
    recorte = mudou[y0:y1, x0:x1]
    alfa = suave(recorte, 0.015, 0.09)
    fora = []
    for p in pesos:
        # some aos poucos longe da letra, para nenhum recorte ter beirada
        longe = suave(p, 0.02, 0.12)
        s = alfa * (p ** 4 / soma) * longe
        ys, xs = np.where(s > 0.02)
        bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        rgb = b[y0 + by0:y0 + by1, x0 + bx0:x0 + bx1]
        img = np.dstack([rgb, s[by0:by1, bx0:bx1]])
        fora.append((Image.fromarray((img * 255 + 0.5).astype("uint8"), "RGBA"), x0 + int(bx0), y0 + int(by0)))
    return fora


def monta_atlas(pecas, tamanho=ATLAS, folga=3):
    """Põe as letras numa imagem só, em prateleiras. Devolve (imagem, [(x, y)])."""
    img, x, y, alta, lugar = Image.new("RGBA", tamanho, (0, 0, 0, 0)), folga, folga, 0, {}
    for i in sorted(range(len(pecas)), key=lambda i: -pecas[i][0].height):
        p = pecas[i][0]
        if x + p.width + folga > tamanho[0]:
            x, y, alta = folga, y + alta + folga, 0
        assert y + p.height + folga <= tamanho[1], "as letras não couberam na imagem"
        img.paste(p, (x, y))
        lugar[i] = (x, y)
        x, alta = x + p.width + folga, max(alta, p.height)
    return img, [lugar[i] for i in range(len(pecas))]


CABECA = """--[[
	LoadingLetters (ModuleScript em ReplicatedFirst): onde fica cada letra do letreiro na foto da tela de carregamento. ESCRITO por
	art/capa/entrada.py, a partir do modelo do letreiro e das fotos: não mexa à mão, rode de novo.
	Aspect = largura / altura da foto; Split = onde começa a segunda metade; cada letra = { linha, x, y, largura e altura na foto (0 a 1), e
	x, y, largura e altura dela na imagem das letras (px) }, na ordem em que acendem.
]]
return {
"""


def escreve_lua(caminho, dados):
    linhas = [f"\tAspect = {FOTO[0] / FOTO[1]:.5f},", f"\tSplit = {(FOTO[0] - 1024) / FOTO[0]:.5f},", f"\tHalf = {1024 / FOTO[0]:.5f},"]
    for lang, pecas in dados.items():
        linhas.append(f"\t{lang} = {{")
        for linha, x, y, w, h, ax, ay in pecas:
            linhas.append(f"\t\t{{ {linha}, {x / FOTO[0]:.5f}, {y / FOTO[1]:.5f}, {w / FOTO[0]:.5f}, {h / FOTO[1]:.5f}, {ax}, {ay}, {w}, {h} }},")
        linhas.append("\t},")
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(CABECA + "\n".join(linhas) + "\n}\n")


def abre(pasta, lang, luz, tempo):
    return Image.open(os.path.join(pasta, f"entrada_{lang}_{luz}_{tempo}.png")).convert("RGB").resize(FOTO, Image.LANCZOS)


def main(pasta, saida, letras_json=None, lua=None):
    os.makedirs(saida, exist_ok=True)
    if letras_json and os.path.exists(letras_json):
        with open(letras_json, encoding="utf-8") as f:
            modelo = json.load(f)
    else:
        modelo = letras_do_modelo()
        if letras_json:
            with open(letras_json, "w", encoding="utf-8") as f:
                json.dump(modelo, f)
    dados = {}
    for lang in LINGUAS:
        for tempo in ("normal", "neve"):
            foto = abre(pasta, lang, "apagado", tempo)
            foto.crop((0, 0, 1024, FOTO[1])).save(os.path.join(saida, f"entrada_{lang}_{tempo}_1.png"), optimize=True)
            foto.crop((FOTO[0] - 1024, 0, FOTO[0], FOTO[1])).save(os.path.join(saida, f"entrada_{lang}_{tempo}_2.png"), optimize=True)
        pecas = separa(abre(pasta, lang, "apagado", "normal"), abre(pasta, lang, "aceso", "normal"), modelo[lang])
        img, lugar = monta_atlas(pecas)
        img.save(os.path.join(saida, f"entrada_{lang}_letras.png"), optimize=True)
        dados[lang] = [(c["linha"], x, y, p.width, p.height, ax, ay) for c, (p, x, y), (ax, ay) in zip(modelo[lang], pecas, lugar)]
        print(lang, len(pecas), "letras", [(p.width, p.height) for p, _, _ in pecas])
    escreve_lua(lua or os.path.join(RAIZ, "src", "ReplicatedFirst", "LoadingLetters.luau"), dados)


if __name__ == "__main__":
    livres = [a for a in sys.argv[1:] if not a.startswith("--")]
    opcoes = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    main(livres[-2], livres[-1], opcoes.get("letras"), opcoes.get("lua"))
