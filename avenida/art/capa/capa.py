"""
Artes da página do jogo e da tela de carregamento, feitas no Blender com os nossos modelos.

    python3 capa.py                       refaz tudo (uma imagem de cada vez, em 2 núcleos)
    python3 capa.py icone pagina_fuga     só essas
    python3 capa.py --rascunho icone      pequena e rápida, na pasta CAPA_TMP (padrão /tmp)
    python3 capa.py --montar pagina_golpe só o acabamento, com as camadas já renderizadas que estão em CAPA_TMP

Precisa do bpy 5.x (Blender como módulo do Python), Pillow e numpy. A letra do logo é a Bangers (OFL), guardada nesta pasta.
"""
import math
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
TMP = os.environ.setdefault("CAPA_TMP", "/tmp")

import elenco as g  # noqa: E402
import estudio as e  # noqa: E402
import cenario as c  # noqa: E402
from estudio import M, mat  # noqa: E402
from mathutils import Vector  # noqa: E402

from PIL import Image  # noqa: E402

import acabamento as a  # noqa: E402

RASCUNHO = MONTAR = False
TRANSPARENTES = ("Laser", "Cupula", "Alarme", "Floco")  # não tapam quem está atrás deles


def camada(nome, tamanho, amostras, vazio=False):
    """Renderiza a cena atual e devolve a imagem no tamanho pedido (no rascunho, menor e esticada)."""
    k = 0.5 if RASCUNHO else 1
    p = os.path.join(TMP, f"camada_{nome}.png")
    if not (MONTAR and os.path.exists(p)):
        e.foto(p, (int(tamanho[0] * k), int(tamanho[1] * k)), max(12, amostras // 4) if RASCUNHO else amostras, vazio)
    return Image.open(p).convert("RGBA").resize(tamanho, Image.LANCZOS)


def notas_voando(rnd, centro, espalha, quantas, larg=0.9, perto=None):
    for _ in range(quantas):
        p = Vector(centro) + Vector(tuple(rnd.uniform(-s, s) for s in espalha))
        g.nota(M(p, tuple(rnd.uniform(-60, 60) for _ in range(2)) + (rnd.uniform(-70, 70),)), dobra=rnd.uniform(0.35, 0.8), larg=larg * rnd.uniform(0.9, 1.15), alto=larg * 0.5, giro=rnd.uniform(0, 6))


# ---------------------------------------------------------------------------------------------------------------------
# 1. o ícone
# ---------------------------------------------------------------------------------------------------------------------

ICONE = dict(
    quadril=(0, 0.2, 1.95), inclina=(15, -7, 12),
    cotE=(-1.42, -0.35, 2.45), pulE=(-1.30, -1.35, 2.95), maoE=("fecha", (0.25, -0.35, 0.9), (0.7, 0.6, 0.1)),
    cotD=(1.40, -0.62, 2.60), pulD=(1.80, -0.62, 3.52), maoD=("fecha", (-0.1, 0.35, 0.9), (0.25, 0.9, -0.1)),
    joeD=(0.52, -1.05, 1.75), torD=(0.55, -0.72, 0.80), peD=(0.1, -0.85, 0.62), cimaD=(0, 0.6, 0.8),
    joeE=(-0.42, 0.10, 1.02), torE=(-0.50, 1.05, 0.85), peE=(0.0, -0.35, -0.95), cimaE=(0, -0.9, 0.35),
)


def icone():
    T = (1024, 1024)
    e.nova_cena()
    rnd = random.Random(5)
    g.ladrao(ICONE, humor="rindo", olhar=(0.15, 0.1), giro_cabeca=(-12, 7, -8), saco_em=M((2.14, 0.72, 2.74), (4, 12, 6), 1.32), saco_kw=dict(notas=9))
    for p, r, d in (((-1.95, -0.6, 4.55), (20, -35, 15), 0.7), ((2.75, -1.3, 4.95), (-15, 30, -20), 0.6), ((-2.1, 0.4, 2.0), (35, 25, 30), 0.7)):
        g.nota(M(p, r), dobra=d, larg=1.0, alto=0.5, giro=rnd.uniform(0, 6))
    e.ceu([(0, (0, 0, 0)), (1, (0, 0, 0))], ambiente=(190, 190, 230), forca=0.55)
    e.painel((-3.2, -5.5, 6.5), (0.3, 0, 3.4), 680, (255, 236, 226), 2.6)
    e.painel((3.2, -6, 2.0), (0.8, 0, 3), 170, (255, 220, 200), 3)
    e.painel((-4.2, 3.4, 4.4), (0, 0, 3.6), 1100, (40, 110, 255), 2.2)
    e.painel((5.2, 3.4, 5.0), (0.8, 0, 3.4), 1200, (255, 40, 50), 2.2)
    e.painel((0.5, 4.0, 8.5), (0.4, 0, 3.8), 500, (255, 240, 230), 2)
    e.camera((-0.45, -6.6, 2.75), (0.62, 0, 3.52), lente=44, giro=-4)
    frente = camada("icone", T, 96, True)
    fundo = a.fundo_sirene(T)
    return a.vivo(a.montar(fundo, frente, contorno=15, sombra=(0, 14)))


# ---------------------------------------------------------------------------------------------------------------------
# 2a. a fuga
# ---------------------------------------------------------------------------------------------------------------------

FUGA = dict(  # passada larga: a sola do pé direito vem para a câmera, a mão esquerda abre e solta notas
    quadril=(0, 0.1, 2.15), inclina=(14, -8, 14),
    cotE=(-1.45, -0.55, 3.25), pulE=(-1.85, -1.55, 3.75), maoE=("abre", (-0.25, -0.35, 0.9), (0.15, -0.9, -0.3)),
    cotD=(1.36, -0.55, 2.75), pulD=(1.36, -0.75, 3.68), maoD=("fecha", (-0.1, 0.35, 0.9), (0.25, 0.9, -0.1)),
    joeD=(0.60, -1.15, 1.95), torD=(0.80, -1.75, 1.05), peD=(0.15, -0.80, 0.75), cimaD=(0, 0.7, 0.7),
    joeE=(-0.45, 0.35, 1.15), torE=(-0.62, 1.35, 1.25), peE=(0.0, -0.10, -1.0), cimaE=(0, -0.95, 0.1),
)


def lojas_da_avenida(rnd):
    V, B = (206, 44, 52), (255, 248, 236)
    doces = ((255, 120, 160), (255, 236, 200), (130, 220, 200), (150, 90, 60))
    c.loja(-1, 24, 34, 13, (255, 206, 104), V, (V, B), "PASTELARIA", (255, 236, 120), V, x=20, cores=((240, 170, 60), (255, 214, 120), (206, 44, 52), (255, 250, 240)))
    c.loja(-1, 60, 34, 14, (110, 80, 214), (52, 34, 120), ((80, 230, 240), (60, 40, 140)), "ARCADE", (110, 250, 255), (36, 24, 92), x=20, vitrine=(110, 230, 255))
    c.loja(-1, 97, 34, 13, (140, 224, 200), (24, 128, 120), ((24, 150, 140), B), "BRINQUEDOS", (255, 240, 150), (24, 120, 120), x=20)
    c.loja(1, 24, 34, 13, (255, 190, 206), (220, 74, 124), ((240, 90, 140), B), "SORVETERIA", (255, 250, 240), (214, 60, 116), x=20, cores=doces)
    c.loja(1, 60, 34, 14, (250, 246, 240), (30, 110, 80), ((30, 130, 92), B), "JOALHERIA", (255, 214, 80), (22, 84, 64), x=20, vitrine=(190, 240, 255), cores=((255, 200, 50), (90, 230, 240), (220, 60, 90), (150, 100, 250)))
    c.loja(1, 97, 34, 13, (246, 206, 150), (140, 76, 40), ((190, 100, 50), B), "PADARIA", (255, 236, 170), (120, 60, 34), x=20)


def longe(rnd):
    """O fundo da avenida: prédios, vulcão, palmeiras e postes."""
    for s, y, n, k in ((-1, 150, "PredioNeon2", 1.0), (1, 150, "PredioNeon1", 1.3), (-1, 210, "PredioFinanceiro1", 0.9), (1, 200, "PredioFinanceiro2", 0.8), (1, 260, "PredioFinanceiro1", 1.1), (-1, 270, "PredioNeon1", 2.0),
                       (-1, 340, "PredioFinanceiro2", 1.3), (1, 340, "PredioNeon2", 1.6)):
        e.modelo(n, (s * rnd.uniform(36, 46), y, 0), giro=-s * 90, esc=k, brilho=2.5)
    e.modelo("Vulcao", (-120, 1250, -10), esc=0.62, brilho=5)
    for i, y in enumerate((8, 43, 79, 116, 150, 190)):
        for s in (-1, 1):
            e.modelo("Coqueiro" if (i + (s > 0)) % 2 else "PalmeiraImperial", (s * 16.3, y + 2 * s, 0.4), giro=rnd.uniform(0, 360), esc=1.15)
            e.modelo("PosteRua", (s * 14.8, y + 17, 0.4), giro=s * 90, esc=1.0, brilho=8)


ACESAS = {"Giroflex": 2.6, "Lamp": 5}


def ceu_da_tarde():
    e.ceu([(0.30, (255, 176, 92)), (0.44, (255, 120, 110)), (0.62, (214, 74, 160)), (0.82, (112, 58, 190)), (1, (54, 38, 140))], ambiente=(196, 170, 230), forca=0.75)
    e.sol((0.25, 1.0, 0.42), 3.2, (255, 170, 90), 8)
    e.sol((-0.7, -1.0, 1.0), 2.1, (255, 226, 214), 12)


def ceu_de_natal():
    e.ceu([(0.28, (255, 170, 170)), (0.42, (190, 130, 230)), (0.62, (70, 110, 226)), (0.85, (30, 58, 160)), (1, (18, 34, 112))], ambiente=(170, 196, 255), forca=0.85)
    e.sol((0.25, 1.0, 0.42), 2.4, (255, 190, 170), 8)
    e.sol((-0.7, -1.0, 1.0), 2.1, (255, 236, 226), 12)


def pagina_natal(lingua="pt"):
    """A fuga com neve, gorro e presentes: para usar até 6 de janeiro."""
    return pagina_fuga(True, lingua)


def pagina_fuga(natal=False, lingua="pt"):
    T = (1920, 1080)
    e.nova_cena()
    rnd = random.Random(11)
    c.NEVE = natal
    c.avenida(rnd, natal)
    lojas_da_avenida(rnd)
    longe(rnd)
    e.modelo("Viatura", (-1.4, 19, 0), giro=6, esc=1.25, chanfro=0.05, acesas=ACESAS)
    e.modelo("Viatura", (9.0, 24, 0), giro=-14, esc=1.25, chanfro=0.05, acesas=ACESAS)
    e.modelo("CarroHatch", (-11, 44, 0), giro=0, esc=1.2)
    for p, cor in (((-2.3, 18.6, 6.2), (255, 40, 50)), ((-0.5, 18.6, 6.2), (50, 110, 255)), ((8.1, 24, 6.2), (255, 40, 50)), ((9.9, 24, 6.2), (50, 110, 255))):
        e.lampada(p, 900, cor, 0.4)
    lad = g.ladrao(FUGA, touca="natal" if natal else (54, 58, 84), humor="rindo", olhar=(-0.1, 0.05), giro_cabeca=(-10, 8, -10), matriz=M((1.75, 0, 0), (0, 0, 6)), saco_em=M((2.16, 0.85, 2.95), (4, 20, 6), 1.35), saco_kw=dict(notas=9))
    pol = g.policial(matriz=M((-3.3, 5.6, 0), (0, 0, 16)), bigode=(80, 46, 26), giro_cabeca=(-16, 0, 4), olhar=(0.7, 0.1))
    pol += g.policial(matriz=M((-7.6, 9.5, 0), (0, 0, 26)), pele=g.PELE2, cabelo=(30, 22, 20), giro_cabeca=(-16, 0, 0), olhar=(0.7, 0.1))
    perto = []
    with g.grupo() as n:
        for p, r, d, l in (((0.35, 0.8, 6.35), (15, -25, 20), 0.6, 0.85), ((4.9, -1.2, 5.3), (10, -30, 20), 0.6, 0.9),
                           ((-3.6, -2.2, 2.4), (30, 30, 30), 0.7, 0.9), ((0.1, -3.4, 1.0), (60, 10, 25), 0.7, 0.8), ((5.2, 0.6, 1.8), (-30, 20, -15), 0.7, 0.9), ((-4.8, 2.4, 1.2), (50, 10, 40), 0.7, 0.9), ((2.9, 2.6, 6.6), (20, -35, 0), 0.6, 0.9)):
            g.nota(M(p, r), dobra=d, larg=l, alto=l * 0.5, giro=rnd.uniform(0, 6))
        if natal:
            g.presente(M((3.05, 0.55, 5.15), (14, 18, 24)), 0.95)
            g.presente(M((4.3, 0.95, 4.85), (-10, 24, -18)), 0.85, (40, 170, 90), (255, 250, 240))
            g.presente(M((-1.0, 0.6, 1.1), (30, -24, 20)), 0.8, (70, 120, 240), (255, 220, 90))
    if natal:
        e.modelo("ArvoreNatal", (1.2, 62, 0), esc=1.0, brilho=5)
        e.modelo("BonecoNeve", (-12.4, 14, 0.4), giro=20, esc=1.25)
        for y in (6, 30, 66):
            for lado in (-1, 1):
                e.modelo("BengalaDoce", (lado * 13.2, y + 3 * lado, 0.4), giro=-lado * 90, esc=1.0)
        c.flocos(rnd, ((-26, 26), (3, 60), (0, 26)), 900)
        perto = c.flocos(rnd, ((-7, 7), (-4.6, 3.5), (-0.5, 9)), 170)
        ceu_de_natal()
    else:
        ceu_da_tarde()
    e.painel((-3.6, -6.2, 6.6), (1.8, 0, 3.4), 700, (255, 236, 222), 2.6)
    e.painel((-2.8, 7.0, 6.0), (1.8, 0, 3.8), 1500, (70, 130, 255), 2.4, lad)
    e.painel((6.8, 3.4, 5.0), (2.4, 0, 3.4), 900, (255, 80, 60), 2.0, lad)
    e.painel((-9.5, 12.5, 7.0), (-5, 6.5, 3.5), 1500, (80, 140, 255), 3.0, pol)
    e.painel((1.5, 12.0, 7.0), (-4, 6.5, 3.5), 1500, (255, 90, 70), 3.0, pol)
    e.camera((0.15, -8.6, 1.75), (-0.05, 0, 3.55 if natal else 3.35), lente=26 if natal else 27, giro=-5, foco=(1.75, 0, 3.5), abertura=1.4)
    fundo, f2, f1, *neve = camadas("natal" if natal else "fuga", T, 40, [pol, lad + n.objs] + ([perto] if natal else []))
    im = a.cena(fundo, [(f2, 6), (f1, 9)], fuga=(0.5, 0.60), forca=0.03)
    for f in neve:
        im.alpha_composite(a.macio(f, 1.6))
    im = a.vivo(im)
    im.alpha_composite(logo(800, "esq", lingua), (30, 18))
    return im


# ---------------------------------------------------------------------------------------------------------------------
# 2b. o golpe
# ---------------------------------------------------------------------------------------------------------------------

GOLPE = dict(  # na ponta do pé: uma mão tira o maço da gaveta, a outra pede silêncio para quem está olhando
    quadril=(0, 0, 1.95), inclina=(13, -9, -8),
    cotE=(-1.55, -0.35, 2.95), pulE=(-2.02, -0.98, 3.05), maoE=("fecha", (-0.35, -0.35, -0.75), (0.5, -0.4, -0.2)),
    cotD=(1.30, -1.05, 2.25), pulD=(-0.10, -1.85, 2.98), maoD=("aponta", (-0.10, 0.12, 1.0), (-0.9, 0.35, 0.0)), polegarD=1,
    joeE=(-0.52, -0.42, 1.12), torE=(-0.55, 0.05, 0.42), peE=(-0.15, -1, -0.12), cimaE=(0, 0, 1),
    joeD=(0.62, -0.20, 1.15), torD=(0.95, 0.80, 0.78), peD=(0.1, -0.35, -0.95), cimaD=(0, -0.95, 0.3),
)

def pagina_golpe():
    T = (1920, 1080)
    e.nova_cena()
    rnd = random.Random(4)
    c.joalheria()
    # a porta aberta para a rua, com o segurança chegando
    from estudio import caixa
    caixa("Vao", (5.6, 0.3, 8.6), (-8.2, 15.95, 4.3), mat((255, 214, 130), 0.5, brilho=1.7), canto=0.05)
    for x in (-11.2, -5.2):
        caixa("Batente", (0.6, 0.9, 9.2), (x, 15.7, 4.5), mat((255, 190, 36), 0.3, metal=0.5), canto=0.1)
    caixa("Verga", (6.6, 0.9, 0.7), (-8.2, 15.7, 9.0), mat((255, 190, 36), 0.3, metal=0.5), canto=0.1)
    for x, y, item, esc in ((0.9, 10.5, "ItemColarPerolas", 0.62), (6.9, 8.5, "ItemDiamanteGigante", 0.66), (11.6, 6.4, "ItemCoroa", 0.85), (-14.5, 9.5, "ItemRelogioOuro", 0.9)):
        c.pedestal(x, y, item, esc=esc)
        e.painel((x, y - 3.0, 10), (x, y, 3), 130, (255, 246, 226), 1.0)
    # o balcão
    branco, ouro = mat((255, 244, 226), 0.35, verniz=0.5), mat((255, 190, 36), 0.28, metal=0.55)
    caixa("Balcao", (9.4, 2.6, 1.9), (-4.6, 0.6, 0.95), mat((34, 128, 124), 0.45, verniz=0.3), canto=0.25)
    caixa("Tampo", (10.0, 3.1, 0.32), (-4.6, 0.6, 2.02), branco, canto=0.14)
    caixa("FrisoB", (9.6, 2.8, 0.16), (-4.6, 0.6, 1.78), ouro, canto=0.06)
    for x in (-8.2, -5.8, -3.4, -1.0):
        caixa("Almofada", (1.9, 0.12, 1.1), (x, -0.74, 0.92), mat((26, 104, 104), 0.45), canto=0.05)
    with g.grupo() as lad:
        g.ladrao(GOLPE, humor="esperto", olhar=(-0.05, -0.05), giro_cabeca=(-13, 9, 4), matriz=M((1.75, -0.5, 0)))
        g.registradora(M((-1.9, 0.75, 2.18), (0, 0, 34), 1.12))
        g.macinho(M((-0.42, -1.62, 2.52), (24, -18, 60), 0.95), 5)
        g.saco(M((4.4, -0.5, 1.22), (-10, 8, -16), 1.18), notas=7)
        e.modelo("ItemCoroa", (4.95, -0.75, 2.62), giro=-20, esc=0.42)
        for p, r, l in (((-0.55, -1.6, 5.0), (10, -30, 20), 0.95), ((-3.9, -2.4, 1.2), (35, 24, -20), 0.95), ((3.0, -2.9, 1.0), (60, 10, 30), 0.9), ((6.6, -1.0, 4.6), (30, -20, 25), 0.9)):
            g.nota(M(p, r), dobra=0.6, larg=l, alto=l / 2, giro=rnd.uniform(0, 6))
        for p, r, t in (((0.02, -2.3, 3.62), (62, 18, 0), 0.24), ((-1.35, -2.6, 1.55), (70, -24, 10), 0.24), ((0.42, -2.4, 1.75), (66, 30, 0), 0.22), ((3.35, -2.4, 3.55), (68, -20, 0), 0.24), ((2.95, -2.2, 5.2), (75, 26, 0), 0.20)):
            g.moeda(M(p, r), t, True)
    with g.grupo() as seg:
        g.policial(matriz=M((-7.3, 6.2, 0), (0, 0, 30)), pele=g.PELE3, cabelo=(60, 34, 20), giro_cabeca=(-14, 0, 6), olhar=(0.5, 0), camisa=(76, 124, 226))
    with g.grupo() as raios_frente:
        c.laser((-12, -2.6, -0.4), (12, -3.2, 3.4), r=0.03)
        c.laser((-7.6, -3.4, 7.8), (-3.4, -3.4, 0.0))
        c.laser((3.0, -3.2, 8.4), (7.6, -3.0, 0.2))
    c.laser((-14, 4.0, 1.6), (16, 5.0, 7.2))
    c.laser((-13, 6.0, 8.6), (15, 3.2, 1.2))
    c.laser((2.2, 5.5, 0.05), (9.0, 5.5, 11.0))
    c.laser((-9.0, 4.0, 0.05), (-1.5, 4.5, 11.0))
    c.sirene((-1.35, 11.5, 7.7), esc=1.2)
    e.lampada((-1.3, 9.6, 6.6), 1300, (255, 30, 44), 0.5)
    e.ceu([(0, (30, 16, 60)), (1, (30, 16, 60))], ambiente=(150, 140, 220), forca=0.8)
    e.painel((-1.5, -7.5, 7.0), (1.6, 0, 3.4), 640, (255, 236, 222), 2.4)
    e.painel((7.5, -5.5, 5.0), (3.0, 0, 2.6), 260, (255, 220, 200), 2.4)
    e.painel((-2.5, 6.0, 6.0), (1.8, 0, 3.8), 1500, (255, 50, 60), 2.2, lad.objs)
    e.painel((8.5, 4.6, 6.0), (2.2, 0, 3.4), 1500, (60, 200, 255), 2.2, lad.objs)
    e.painel((-9.5, 0.0, 6.5), (-7.3, 6, 3.2), 700, (255, 226, 200), 2.0, seg.objs)
    e.camera((0.45, -9.8, 4.7), (0.25, 0, 2.95), lente=30, giro=4, foco=(1.6, -0.5, 3.6), abertura=1.6)
    fundo, f2, f1, f0 = camadas("golpe", T, 44, [seg.objs, lad.objs, raios_frente.objs])
    luz = na_foto((-1.35, 11.5, 6.6))
    for giro in (14, 178):
        fundo = a.feixe(fundo, luz, giro, 26, (255, 34, 48), 0.62)
    balcao = [(0, 522), (480, 557), (480, 1080), (0, 1080)]  # o guarda está atrás dele
    im = a.cena(fundo, [(f2, 6, balcao), (f1, 9)], forca=0)
    im = a.vivo(a.somar_luz(im, f0))
    return im


# ---------------------------------------------------------------------------------------------------------------------
# 2c. a base cheia
# ---------------------------------------------------------------------------------------------------------------------

DONO = dict(  # sentado no alto do monte, de braços abertos, no susto
    quadril=(0, 0, 0.55), inclina=(6, 4, 0),
    cotE=(-1.45, -0.55, 1.55), pulE=(-2.05, -0.95, 2.45), maoE=("abre", (-0.45, -0.25, 0.85), (0.3, -0.9, 0.2)),
    cotD=(1.45, -0.55, 1.75), pulD=(2.00, -0.95, 2.70), maoD=("abre", (0.40, -0.25, 0.85), (-0.3, -0.9, 0.2)),
    joeE=(-0.80, -1.25, 0.95), torE=(-1.05, -1.95, 0.05), peE=(-0.25, -0.9, 0.45), cimaE=(0, 0.4, 0.9),
    joeD=(0.80, -1.25, 0.95), torD=(1.05, -1.95, 0.05), peD=(0.25, -0.9, 0.45), cimaD=(0, 0.4, 0.9),
)
PUXA = dict(  # vizinho da esquerda: na ponta do pé, puxa um maço do monte e olha para a câmera
    quadril=(0, 0, 1.90), inclina=(12, 10, 26),
    cotE=(-1.42, -0.55, 2.25), pulE=(-1.22, -1.40, 2.55), maoE=("fecha", (0.3, -0.5, 0.7), (0.8, 0.3, 0.2)),
    cotD=(1.65, 0.05, 2.72), pulD=(2.45, 0.10, 2.40), maoD=("fecha", (0.8, 0.05, -0.5), (0.1, -0.3, -0.9)),
    joeE=(-0.62, -0.55, 1.10), torE=(-0.72, 0.15, 0.40), peE=(0.35, -1, -0.10), cimaE=(0, 0, 1),
    joeD=(0.45, -0.55, 1.20), torD=(0.80, 0.55, 1.30), peD=(0.15, -0.05, -1.0), cimaD=(0, -1, 0.1),
)
CARREGA = dict(  # vizinho da direita: foge abraçado num monte de maços
    quadril=(0, 0, 1.98), inclina=(-4, 8, 22),
    cotE=(-1.18, -0.70, 2.30), pulE=(-0.55, -1.45, 2.20), maoE=("fecha", (0.9, -0.25, 0.1), (0.1, 0.5, 0.8)),
    cotD=(1.22, -0.55, 2.25), pulD=(0.75, -1.40, 2.05), maoD=("fecha", (-0.9, -0.25, 0.1), (0.0, 0.5, 0.8)),
    joeD=(0.72, -1.05, 1.75), torD=(0.98, -1.20, 0.78), peD=(0.35, -0.85, 0.45), cimaD=(0, 0.5, 0.85),
    joeE=(-0.42, 0.25, 1.08), torE=(-0.62, 1.20, 1.10), peE=(0.0, -0.20, -1.0), cimaE=(0, -0.95, 0.2),
)
ESPIA = dict(  # o terceiro vizinho, pendurado no muro
    quadril=(0, 0.4, 0.2), inclina=(8, 0, 0),
    cotE=(-1.10, -0.10, 0.62), pulE=(-1.15, -0.55, 0.98), maoE=("fecha", (0, -0.6, -0.5), (0, 0.6, -0.8)),
    cotD=(1.10, -0.10, 0.62), pulD=(1.15, -0.55, 0.98), maoD=("fecha", (0, -0.6, -0.5), (0, 0.6, -0.8)),
    joeE=(-0.4, 0.4, -0.8), torE=(-0.4, 0.5, -1.7), peE=(0, -1, 0), joeD=(0.4, 0.4, -0.8), torD=(0.4, 0.5, -1.7), peD=(0, -1, 0),
)


def pagina_base():
    T = (1920, 1080)
    e.nova_cena()
    rnd = random.Random(8)
    c.ladrilho(-60, 60, -14, 60, 4, (104, 204, 84), (84, 184, 74), aspereza=0.9)
    e.modelo("Casa3", (0.4, 17.0, 0.2), esc=1.02, brilho=3)
    c.muro(-46, -11.0, 17)
    c.muro(12.0, 47, 17)
    for x, y, n, k in ((-17, 21, "ArvoreRedonda", 1.2), (19, 22, "ArvoreFlorida", 1.2), (27, 20, "Coqueiro", 1.5), (-26, 22, "Coqueiro", 1.6), (-9.6, 14.6, "Arbusto1", 1.2), (10.4, 14.6, "Arbusto2", 1.2)):
        e.modelo(n, (x, y, 0), giro=rnd.uniform(0, 360), esc=k)
    e.modelo("Farm", (9.0, 6.6, 0.4), giro=-24, esc=1.25, brilho=3, chanfro=0.03)
    e.modelo("Cofre", (-7.6, 7.4, 2.1), giro=24, esc=1.35, chanfro=0.03)
    for i, (x, y) in enumerate(((-9.9, 5.6), (-9.0, 5.0), (7.0, 4.4), (11.6, 4.6), (12.6, 6.4))):
        for k in range(2 + i % 3):
            g.macinho(M((x, y, 0.42 * 1.25 * k), (0, 0, 20 * i + 9 * k), 1.25), 5)
    h, montinho = c.monte(0.35, 4.0, 5.6, 2.7, rnd, 1100, 95)
    e.modelo("ItemDiamanteGigante", (3.6, 2.4, h(3.6, 2.4) - 0.2), giro=10, esc=0.42, brilho=2)
    e.modelo("ItemCoroa", (-2.7, 1.9, h(-2.7, 1.9) - 0.1), giro=14, esc=0.55, brilho=2)
    with g.grupo() as dono:
        g.ladrao(DONO, humor="susto", olhar=(-0.35, -0.35), giro_cabeca=(-2, 6, -10), matriz=M((0.55, 2.55, h(0.55, 2.55) - 0.12), esc=1.16))
        for p, r, l in (((-1.7, 1.2, 7.1), (10, -30, 20), 0.9), ((3.3, 1.6, 7.3), (-15, 28, -20), 0.95), ((3.9, 1.4, 5.0), (40, 10, 30), 0.85)):
            g.nota(M(p, r), dobra=0.6, larg=l, alto=l / 2, giro=rnd.uniform(0, 6))
    with g.grupo() as v1:
        laranja = e.listrado((255, 140, 36), (255, 236, 200), 0.62, 0.62, fase=0.1)
        g.ladrao(PUXA, humor="esperto", olhar=(0.25, -0.05), giro_cabeca=(-10, 4, 0), matriz=M((-4.0, -0.7, 0), (0, 0, 4)), camisa=laranja, touca=(30, 150, 130), pele=g.PELE2, cabelo=(34, 24, 24), tenis=(255, 205, 50), calca=(70, 50, 110), luva=(48, 44, 66))
        g.macinho(M((-0.78, -0.66, 1.74), (14, 26, 12), 1.1), 5)
        g.saco(M((-6.2, 0.2, 1.05), (-8, -10, 14), 1.02), notas=6)
    with g.grupo() as v2:
        roxo = mat((150, 74, 232), 0.75, relevo=0.25, grao=60)
        g.ladrao(CARREGA, humor="rindo", olhar=(-0.35, 0.05), giro_cabeca=(-4, 6, -34), matriz=M((4.6, -0.7, 0), (0, 0, 14)), camisa=roxo, touca=(236, 60, 120), pele=g.PELE3, cabelo=(232, 158, 60), tenis=(70, 200, 240), calca=(38, 60, 110), luva=(60, 44, 84))
        base = M((4.6, -0.7, 0), (0, 0, 14))
        for k in range(4):
            g.macinho(base @ M((0.12 + 0.06 * (k % 2), -1.42, 2.28 + 0.40 * k), (rnd.uniform(-5, 5), rnd.uniform(-5, 5), rnd.uniform(-14, 14)), 1.05), 5)
        for p, r, l in (((6.9, -0.6, 4.4), (10, 30, 20), 0.9), ((7.3, 0.2, 1.6), (-20, -20, 15), 0.9)):
            g.nota(M(p, r), dobra=0.7, larg=l, alto=l / 2, giro=rnd.uniform(0, 6))
    with g.grupo() as v3:
        g.ladrao(ESPIA, humor="esperto", olhar=(0.5, -0.3), giro_cabeca=(4, 0, 6), matriz=M((-14.6, 17.6, 4.0), esc=1.7), camisa=mat((60, 180, 230), 0.7), touca=(250, 200, 60), pele=g.PELE, cabelo=(60, 36, 24))
    with g.grupo() as cao:  # em pé na grama, na frente do monte, com os dentes na barra da calça
        e.modelo("Cachorro", (2.35, -1.5, 0), giro=250, esc=1.12, chanfro=0.02)
    for x, y, z, t in ((-34, 120, 34, 20), (30, 130, 40, 24), (4, 140, 58, 18), (62, 120, 30, 18), (-66, 125, 46, 22)):
        c.nuvem((x, y, z), t, rnd, (255, 255, 255), 0.35)
    e.ceu([(0.45, (190, 236, 255)), (0.70, (96, 190, 255)), (1, (34, 116, 240))], ambiente=(190, 215, 255), forca=0.8)
    e.sol((-0.55, -0.75, 1.15), 2.7, (255, 238, 212), 5)
    gente = dono.objs + v1.objs + v2.objs
    e.painel((-5.0, 6.5, 8.5), (-2, 0, 3.2), 900, (255, 236, 190), 2.5, gente)
    e.painel((8.5, 6.0, 8.0), (3.5, 0, 3.2), 1000, (150, 220, 255), 2.5, gente)
    e.painel((0.2, -8.5, 5.0), (0.2, 0, 3.4), 260, (255, 240, 226), 3)
    e.camera((0.2, -12.4, 4.6), (0.2, 0, 3.75), lente=31, giro=-2, foco=(0.5, 1.0, 4), abertura=2.0)
    fundo, f3, fd, f1, f2, fc = camadas("base", T, 40, [v3.objs, dono.objs, v1.objs, v2.objs, cao.objs])
    return a.vivo(a.cena(fundo, [(f3, 4), (fd, 7), (f1, 9), (f2, 9), (fc, 9)], forca=0, vinheta=0.2), 1.12, 0.18)


# ---------------------------------------------------------------------------------------------------------------------
# 3. a tela de carregamento
# ---------------------------------------------------------------------------------------------------------------------

def capa_carregando():
    """Sem texto. O logo do jogo fica por cima entre 15% e 47% da altura e a barra em 70%: o céu é calmo, o rosto fica entre 43% e
    66% e embaixo só tem asfalto. No celular em pé sobra o terço do meio: o ladrão inteiro cabe nele."""
    T = (1920, 1080)
    e.nova_cena()
    rnd = random.Random(21)
    c.avenida(rnd)
    lojas_da_avenida(rnd)
    longe(rnd)
    e.modelo("Viatura", (-5.6, 17, 0), giro=10, esc=1.25, chanfro=0.05, acesas=ACESAS)
    e.modelo("Viatura", (6.2, 21, 0), giro=-10, esc=1.25, chanfro=0.05, acesas=ACESAS)
    for x, y in ((-5.6, 16.6), (6.2, 20.6)):
        e.lampada((x - 0.9, y, 6.2), 350, (255, 40, 50), 0.4)
        e.lampada((x + 0.9, y, 6.2), 350, (50, 110, 255), 0.4)
    with g.grupo() as lad:
        g.ladrao(dict(ICONE, cotD=(1.36, -0.55, 2.52), pulD=(1.36, -0.75, 3.46)), humor="rindo", olhar=(0.05, 0.05), giro_cabeca=(-10, 6, -6), matriz=M((-0.42, 0, 0)), saco_em=M((1.50, 0.95, 2.80), (4, 18, 30), 1.12), saco_kw=dict(notas=8))
        for p, r in (((-1.75, 0.2, 2.1), (20, -35, 15)), ((1.9, -0.6, 4.75), (-15, 30, -20)), ((-1.9, 1.2, 4.9), (35, 25, 30)), ((-7.0, 0.8, 5.3), (10, 30, -10)), ((4.1, 0.4, 1.3), (20, -25, 25)), ((7.4, 1.6, 4.1), (30, 20, 10)), ((-7.4, 2.0, 1.7), (-20, 24, 18))):
            g.nota(M(p, r), dobra=0.65, larg=0.9, alto=0.45, giro=rnd.uniform(0, 6))
    with g.grupo() as pol:
        g.policial(matriz=M((-5.2, 4.6, 0), (0, 0, 24)), bigode=(80, 46, 26), giro_cabeca=(-16, 0, 8), olhar=(0.7, 0.1))
        g.policial(matriz=M((5.6, 5.4, 0), (0, 0, -24)), pele=g.PELE2, cabelo=(30, 22, 20), giro_cabeca=(-16, 0, -8), olhar=(-0.7, 0.1))
    ceu_da_tarde()
    e.painel((-3.6, -7.5, 7.4), (0, 0, 3.4), 900, (255, 236, 222), 2.6)
    e.painel((-4.6, 6.0, 6.0), (0, 0, 3.8), 1300, (70, 130, 255), 2.4, lad.objs)
    e.painel((5.0, 4.6, 6.0), (0, 0, 3.4), 1200, (255, 80, 60), 2.2, lad.objs)
    e.painel((-9.5, 10.5, 7.0), (-5, 5, 3.5), 1200, (80, 140, 255), 3.0, pol.objs)
    e.painel((10.5, 11.0, 7.0), (5, 5, 3.5), 1200, (255, 90, 70), 3.0, pol.objs)
    e.camera((0, -14.6, 3.2), (0, 0, 4.42), lente=33, foco=(0, 0, 3.5), abertura=1.8)
    fundo, f2, f1 = camadas("carregando", T, 40, [pol.objs, lad.objs])
    im = a.cena(fundo, [(f2, 5), (f1, 7)], fuga=(0.5, 0.62), forca=0.03)
    return a.vivo(a.calma(im, 0.80))


def na_foto(p):
    """Onde o ponto da cena cai na foto (x e y de 0 a 1, o y para baixo)."""
    import bpy
    bpy.context.view_layer.update()  # sem render antes (--montar), a câmera ainda não tomou o lugar
    from bpy_extras.object_utils import world_to_camera_view
    v = world_to_camera_view(bpy.context.scene, bpy.context.scene.camera, Vector(p))
    return v.x, 1 - v.y


def camadas(nome, tamanho, amostras, grupos, amostras_frente=None):
    """A cena em camadas: o fundo (os personagens só fazem sombra nele) e cada grupo de objetos sozinho, com fundo transparente e a
    luz da cena inteira. Assim o borrão de velocidade do fundo não puxa fantasmas dos personagens."""
    import bpy
    todos = [o for o in bpy.context.scene.objects if o.type in ("MESH", "FONT")]
    dentro = [set(x) for x in grupos]
    frente = set().union(*dentro)

    def so(mostra):
        for o in todos:
            o.visible_camera = mostra(o)
    so(lambda o: o not in frente)
    out = [camada(nome + "_fundo", tamanho, amostras)]
    cam = bpy.context.scene.camera.data
    cam.dof.use_dof = False
    so(lambda o: True)
    for i, x in enumerate(dentro):
        for o in todos:  # o resto da cena vira buraco: quem está na frente tapa, quem está atrás não aparece
            o.is_holdout = o not in x
            if o not in x and o.name.startswith(TRANSPARENTES):
                o.hide_render = True
        out.append(camada(f"{nome}_{i}", tamanho, amostras_frente or amostras, True))
        for o in todos:
            o.hide_render = False
    return out


# ---------------------------------------------------------------------------------------------------------------------
# o logo
# ---------------------------------------------------------------------------------------------------------------------

# o nome nas duas línguas: a primeira linha amarela, a segunda branca, como no letreiro da praça (Entradas.py)
NOME = {"pt": ("ROUBE A", "AVENIDA"), "en": ("ROB THE", "AVENUE")}


def logo(larg=1000, beta="dir", lingua="pt"):
    """ROUBE A AVENIDA (ou ROB THE AVENUE) em letras 3D da Bangers, com contorno de tinta, sombra dura e o carimbo BETA. Fica guardado em CAPA_TMP."""
    p = os.path.join(TMP, f"logo_{lingua}.png")
    if not os.path.exists(p):
        subprocess.run([sys.executable, os.path.abspath(__file__), f"logo_{lingua}"], check=True)
    im = Image.open(p)
    if beta:
        q = a.carimbo("BETA", 300, giro=7, cor=(255, 92, 84), cor2=(222, 24, 52), letra=(255, 255, 255), brilho=(255, 140, 120))
        tela = Image.new("RGBA", (im.width + 40, im.height + int(q.height * 0.72)), (0, 0, 0, 0))
        tela.alpha_composite(im, (0, 0))
        tela.alpha_composite(q, (tela.width - q.width if beta == "dir" else 40, tela.height - q.height))
        im = tela.crop(tela.getbbox())
    return im.resize((larg, int(im.height * larg / im.width)), Image.LANCZOS)


def fazer_logo(lingua="pt"):
    T = (2000, 1240)
    e.nova_cena()
    base = M((0, 0, 0), (0, 0, 0))
    um, dois = NOME[lingua]
    # (texto, tamanho da letra, altura, x, largura do bloco, cor da frente, cor do lado, fundo, arco)
    for txt, tam, z, x, bloco, cor, lado, fundo, arco in (
        (um, 2.95, 1.12, -0.34, 9.5, ((255, 142, 0), (255, 226, 50)), (196, 62, 0), 0.40, 1),
        (dois, 3.05, -1.06, 0.10, 10.6, ((255, 214, 196), (255, 255, 252)), (214, 10, 40), 0.40, -1)):
        n = len(txt)
        # letra por letra, num arco leve e cada uma um pouco girada; o bloco inteiro fecha na largura pedida
        import bpy
        larguras = []
        for ch in txt:
            o = e.texto("medida", ch if ch != " " else "I", tam, 0.01, mat((0, 0, 0)), chanfro=0)
            bpy.context.view_layer.update()
            larguras.append(o.dimensions.x * (1.0 if ch != " " else 0.72))
            bpy.data.objects.remove(o)
        vao = tam * 0.045
        estica = bloco / (sum(larguras) + vao * (n - 1))
        larguras, vao = [v * estica for v in larguras], vao * estica
        total = sum(larguras) + vao * (n - 1)
        px = x - total / 2
        for i, ch in enumerate(txt):
            cx = px + larguras[i] / 2
            px += larguras[i] + vao
            if ch == " ":
                continue
            t = (cx - x) / (total / 2)
            cresce = 1 + 0.12 * abs(t) ** 1.5
            zz = z + arco * 0.09 * (1 - t * t)
            pos = M((cx, 0, zz), (90, -t * (3 if arco > 0 else -2), 0), (estica, cresce, 1))
            e.texto("frente", ch, tam, fundo * 0.35, e.degrade(*cor, 0.3, 0.6, 0.12), base @ M((0, -fundo * 0.9, 0)) @ pos, chanfro=0.055)
            e.texto("lado", ch, tam, fundo, mat(lado, 1.0), base @ pos, chanfro=0.075)
    e.ceu([(0, (0, 0, 0)), (1, (0, 0, 0))], ambiente=(230, 220, 235), forca=0.7)
    e.painel((-4, -7, 7), (0, 0, 0.5), 720, (255, 246, 230), 3)
    e.painel((5, -5, -3), (0, 0, 0), 260, (255, 220, 200), 4)
    e.camera((-2.2, -21, -5.2), (0, 0, -0.02), lente=66, giro=0)
    im = camada(f"logo_{lingua}", T, 96, True)
    out = Image.new("RGBA", T, (0, 0, 0, 0))
    out = a.montar(out, im, contorno=30, sombra=(6, 26))
    # luz de cima para baixo nas letras
    out = out.rotate(4, Image.BICUBIC, expand=True)
    out.crop(out.getbbox()).save(os.path.join(TMP, f"logo_{lingua}.png"))
    return out


def icone_nome(lingua="pt"):
    """O ícone com o nome do jogo embaixo: a cena sobe um pouco para o logo não tapar o rosto."""
    global MONTAR
    antes, MONTAR = MONTAR, True  # a camada do ladrão é a mesma do ícone sem nome
    frente = camada("icone", (1024, 1024), 96, True)
    MONTAR = antes
    sobe, T = 36, 1024
    alta = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    alta.paste(frente.crop((0, sobe, T, T)), (0, 0))
    alta.paste(frente.crop((0, T - 6, T, T)).resize((T, sobe)), (0, T - sobe))  # as pernas seguem até a borda
    im = a.vivo(a.montar(a.fundo_sirene((T, T)), alta, contorno=15, sombra=(0, 14)))
    chao = Image.new("L", (1, T), 0)  # o pé da imagem escurece: o nome assenta nele e as pernas não aparecem entre as letras
    chao.putdata([int(235 * max(0.0, (y - 800) / (T - 800)) ** 1.3) for y in range(T)])
    im.alpha_composite(a.chapa((T, T), a.TINTA, chao.resize((T, T))))
    nome = logo(990, None, lingua)
    im.alpha_composite(nome, ((T - nome.width) // 2, T - nome.height - 8))
    return im


def icone_beta():
    """O mesmo ícone com o carimbo BETA (para o dono escolher)."""
    im = Image.open(os.path.join(TMP, "r_icone.png") if RASCUNHO else os.path.join(HERE, "icone.png")).convert("RGBA").resize((1024, 1024), Image.LANCZOS)
    c = a.carimbo("BETA", 250)
    im.alpha_composite(c, (26, 1024 - c.height - 18))
    return im


CENAS = {"icone": (icone, (512, 512)), "icone_beta": (icone_beta, (512, 512)),
         "icone_pt": (icone_nome, (512, 512)), "icone_en": (lambda: icone_nome("en"), (512, 512)),
         "pagina_fuga": (pagina_fuga, (1920, 1080)), "pagina_golpe": (pagina_golpe, (1920, 1080)),
         "pagina_base": (pagina_base, (1920, 1080)), "pagina_natal": (pagina_natal, (1920, 1080)),
         "pagina_fuga_en": (lambda: pagina_fuga(lingua="en"), (1920, 1080)),
         "capa_carregando": (capa_carregando, (1920, 1080))}
FEITOS_AQUI = {"logo_pt": fazer_logo, "logo_en": lambda: fazer_logo("en")}  # peças que as cenas pedem sozinhas (não viram arquivo da pasta)


def main(nomes):
    global RASCUNHO, MONTAR
    RASCUNHO, MONTAR = "--rascunho" in nomes, "--montar" in nomes
    opcoes = [n for n in nomes if n.startswith("--")]
    nomes = [n for n in nomes if not n.startswith("--")] or list(CENAS)
    if len(nomes) > 1:  # um processo por imagem: a memória do Blender volta inteira
        for n in nomes:
            subprocess.run([sys.executable, os.path.abspath(__file__), *opcoes, n], check=True)
        return
    if nomes[0] in FEITOS_AQUI:
        FEITOS_AQUI[nomes[0]]()
        return
    f, tam = CENAS[nomes[0]]
    im = f().convert("RGB")
    destino = os.path.join(TMP, f"r_{nomes[0]}.png") if RASCUNHO else os.path.join(HERE, nomes[0] + ".png")
    im.resize(tam, Image.LANCZOS).save(destino, optimize=True)
    print("gravado", destino)


if __name__ == "__main__":
    main(sys.argv[1:])
