"""
As figurinhas dos VEÍCULOS DA CORRIDA (Config.Rides): veic_<id> (aceso) e veic_<id>_sombra (o que ainda é surpresa na garagem), dos seis, e a veic_taca, a
taça de ouro mascarada com asas de pombo no lugar das alças. Os veículos são os próprios modelos do jogo (blender/Veiculos.py e VeiculosB.py), arredondados só
na foto e de três quartos, todos correndo para a direita, com o fundo transparente e o contorno de tinta dos outros ícones (icones_base.render).
Saída: avenida/art/icons/<nome>.png, 512 × 512.

  python3 avenida/art/icones_veiculos.py                          # todos
  python3 avenida/art/icones_veiculos.py veic_patinete veic_taca  # só esses (a sombra sai junto)
  python3 avenida/art/icones_veiculos.py --acaba                  # só o acabamento (o contorno e as sombras), nas figurinhas que já existem
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
import Corrida  # noqa: E402
import lowpoly as lp  # noqa: E402
import Veiculos  # noqa: E402
import VeiculosB  # noqa: E402
from PIL import Image, ImageChops, ImageFilter  # noqa: E402

EDGE = 16  # a folga em volta do desenho, em pixels
TINTA = 11  # a grossura do contorno, em pixels do desenho: na tela a figurinha tem um quarto do tamanho
# de onde a câmera olha: do lado direito e um pouco de cima, com a frente do veículo (-Z) para a direita de quem vê
VISTAS = {"Bicicleta": (1.35, 0.42, -0.80), "Patinete": (1.30, 0.42, -0.95), "Hoverboard": (1.00, 0.95, -0.95), "Rolima": (1.05, 0.72, -1.05), "Carrinho": (1.15, 0.50, -1.00), "Capivara": (1.00, 0.34, -1.20)}
NOITE, LUAR = ((66, 78, 150), (24, 31, 76)), (150, 170, 240)  # a sombra: de cima para baixo, e a luz da beirada


def redondo(faz, vista):
    """O modelo do jogo, sem a Pivot, com as curvas subdivididas: a dobra de tubo e de roda alisa, a quina de chapa e a beirada solta ficam no lugar."""
    def make():
        m = faz()
        m.view = vista
        for key in [k for k in m.groups if k[0] == lp.PIVOT]:
            del m.groups[key]
        cru = m.realize

        def realize():
            objetos = cru()
            for o in objetos:
                bm = bmesh.new()
                bm.from_mesh(o.data)
                bm.verts.ensure_lookup_table()
                bm.edges.ensure_lookup_table()
                viva = [1.0 if len(e.link_faces) != 2 else max(0.0, min(1.0, (math.degrees(e.calc_face_angle(math.pi)) - 52) / 28)) for e in bm.edges]
                solta = [1.0 if v.is_boundary else 0.0 for v in bm.verts]
                bm.free()
                o.data.attributes.new("crease_edge", "FLOAT", "EDGE").data.foreach_set("value", viva)
                o.data.attributes.new("crease_vert", "FLOAT", "POINT").data.foreach_set("value", solta)
                mod = o.modifiers.new("Redondo", "SUBSURF")
                mod.levels = mod.render_levels = 2
            return objetos
        m.realize = realize
        return m
    return make


def taca():
    """A taça da corrida: ouro gordo, a máscara de ladrão amarrada na barriga, um olho desconfiado e, no lugar das alças, as asas de pombo do tênis da corrida."""
    m = lp.Model("veic_taca", limit=99999, view=(0.22, 0.20, -1.4))
    ouro, escuro, claro, tinta = Corrida.GOLD, Corrida.GOLD_D, Corrida.GOLD_L, Veiculos.TINTA
    m.lathe("Taca", ouro, [(0, -0.95), (0.40, -0.95), (0.46, -0.82), (0.40, -0.62), (0.62, -0.46), (1.12, -0.10), (1.48, 0.50), (1.66, 1.30), (1.72, 2.02), (1.60, 2.10), (0, 2.02)], segments=72)
    m.torus("Boca", claro, 1.66, 0.17, (0, 2.06, 0), segments=72, tube_segments=18)
    m.torus("Colar", claro, 0.44, 0.13, (0, -0.86, 0), segments=48, tube_segments=14)
    m.lathe("Pe", ouro, [(0, -1.75), (1.02, -1.75), (1.10, -1.62), (1.00, -1.46), (0.52, -1.28), (0.34, -1.02), (0.34, -0.80), (0, -0.80)], segments=60)
    m.lathe("Base", tinta, [(0, -2.35), (1.30, -2.35), (1.42, -2.22), (1.38, -1.86), (1.24, -1.72), (0, -1.70)], segments=60)
    m.torus("Friso", escuro, 1.40, 0.07, (0, -2.02, 0), segments=60, tube_segments=10)
    # a máscara: a faixa em volta da barriga, com o nó atrás
    m.lathe("Mascara", tinta, [(1.40, 0.36), (1.56, 0.42), (1.74, 0.86), (1.80, 1.30), (1.70, 1.42), (1.50, 1.42)], segments=72)
    for lado, meia in ((-1, 0.0), (1, 0.34)):
        x = lado * 0.66
        m.sphere("Olho", base.WHITE, 1.0, (x, 0.92, -1.50), rot=(-10, -lado * 22, -lado * 6), scale=(0.44, 0.40, 0.24), segments=40, rings=24)
        m.sphere("Pupila", tinta, 1.0, (x - 0.02, 0.88 - meia * 0.2, -1.72), rot=(-10, -lado * 22, 0), scale=(0.19, 0.22, 0.10), segments=32, rings=18)
        m.sphere("Luz", base.WHITE, 0.07, (x + 0.05, 0.98 - meia * 0.2, -1.83), segments=16, rings=10)
        if meia:  # a pálpebra de quem está de olho no segundo lugar
            m.sphere("Palpebra", tinta, 1.0, (x, 1.10, -1.52), rot=(-10, -lado * 22, 10), scale=(0.48, 0.30, 0.27), segments=36, rings=20)
    # as asas: três penas gordas de cada lado e o ombro por cima
    for lado in (-1, 1):
        raiz = (lado * 1.52, 1.10, 0.0)
        for k, (giro, comp, larg) in enumerate(((58, 2.05, 0.40), (30, 1.85, 0.38), (2, 1.45, 0.34))):
            a = math.radians(giro)
            x, y = raiz[0] + lado * math.cos(a) * comp / 2, raiz[1] + math.sin(a) * comp / 2 - 0.1
            m.sphere("Pena", Corrida.WING, 1.0, (x, y, 0.10 - 0.10 * k), rot=(0, 0, lado * giro), scale=(comp / 2 + 0.1, larg, 0.26), segments=36, rings=20)
        m.sphere("Ombro", Corrida.WING_D, 1.0, (raiz[0] + lado * 0.16, raiz[1] + 0.02, -0.26), rot=(0, 0, lado * 28), scale=(0.52, 0.36, 0.24), segments=32, rings=18)
    return m


ICONS = {"veic_" + id_.lower(): redondo(faz, VISTAS[id_]) for id_, faz in Veiculos.MODELOS + VeiculosB.MODELOS if id_ in VISTAS}
ICONS["veic_taca"] = taca


def recorte(aceso):
    """Só o veículo, sem o contorno de tinta em volta: o contorno é a única parte do desenho com a cor da tinta exata (icones_base.render)."""
    rgb = np.asarray(aceso.convert("RGB")).astype(int)
    tinta = np.abs(rgb - np.array(base.INK)).max(axis=2) <= 1
    cru = Image.fromarray(np.where(tinta | (np.asarray(aceso.getchannel("A")) < 200), 0, 255).astype(np.uint8), "L").filter(ImageFilter.MedianFilter(3))
    liso = cru.resize((aceso.width * 3, aceso.height * 3), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2.2)).point(lambda a: max(0, min(255, (a - 104) * 5)))
    return liso.resize(aceso.size, Image.LANCZOS)


def contorno(aceso, alfa):
    """O contorno de tinta de novo, da mesma grossura para todo lado: o da base cresce em quadrado e deixa quina em volta das rodas."""
    largo = alfa
    for raio in (TINTA * 0.35, TINTA * 0.7, TINTA):
        for k in range(40):
            a = 2 * math.pi * k / 40
            largo = ImageChops.lighter(largo, ImageChops.offset(alfa, round(raio * math.cos(a)), round(raio * math.sin(a))))
    largo = largo.resize((aceso.width * 2, aceso.height * 2), Image.BICUBIC).filter(ImageFilter.GaussianBlur(4)).point(lambda a: max(0, min(255, (a - 100) * 5))).resize(aceso.size, Image.LANCZOS)
    pronto = Image.new("RGBA", aceso.size, base.INK + (0,))
    pronto.putalpha(largo)
    dentro = aceso.copy()
    dentro.putalpha(alfa)
    pronto.alpha_composite(dentro)
    return pronto


def sombra(aceso, alfa):
    """O veículo de noite: a silhueta de verdade (com o vão das rodas e dos raios), o relevo só de leve e o luar na beirada. Dá para adivinhar o que é, e a cor
    fica para o dia de abrir."""
    alto = Image.linear_gradient("L").resize(aceso.size)
    cima, baixo = (Image.new("RGB", aceso.size, c) for c in NOITE)
    corpo = Image.composite(baixo, cima, alto)
    relevo = aceso.convert("L").filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: int(v * 0.20))
    corpo.paste(Image.new("RGB", aceso.size, LUAR), (0, 0), relevo)
    dentro = alfa.filter(ImageFilter.MinFilter(5))
    beira = ImageChops.subtract(alfa, dentro).filter(ImageFilter.GaussianBlur(0.8))
    # a luz vem do alto, da esquerda: só esse lado da beirada acende
    luz = ImageChops.multiply(beira, ImageChops.invert(ImageChops.offset(alfa, 4, 5)))
    corpo.paste(Image.new("RGB", aceso.size, LUAR), (0, 0), luz)
    corpo.putalpha(alfa)
    return corpo


def desenha(name, de_novo=True):
    path = os.path.join(base.OUT, name + ".png")
    if de_novo:
        base.render(ICONS[name](), path, EDGE)
    aceso = Image.open(path).convert("RGBA")
    alfa = recorte(aceso)
    contorno(aceso, alfa).save(path, optimize=True)
    if name != "veic_taca":
        sombra(aceso, alfa).save(os.path.join(base.OUT, name + "_sombra.png"), optimize=True)


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    pedidos = [a for a in sys.argv[1:] if a != "--acaba"]
    for nome in pedidos or ICONS:
        desenha(nome, "--acaba" not in sys.argv)
        print("ok", nome, flush=True)
