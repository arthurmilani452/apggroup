"""
Capas de personagem grande: dois bonecos por imagem, cabeça maior que o corpo, dia claro e fundo limpo, para o rosto e a cena lerem
no tamanho do celular. São a pagina_roubo.png, a pagina_invasao.png e a pagina_noel.png; o resto da pasta sai do capa.py, de onde vêm as peças.

    CAPA_TMP=pasta python3 grandes.py [--rascunho] [--montar] [--nome=pt|en] roubo|invasao|natal
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import capa as k  # noqa: E402
from capa import M, a, c, e, g, mat  # noqa: E402

CAB = 1.24
for nome in ("cabeca", "nuca", "quepe"):  # a cabeça maior que o corpo
    def nova(orig):
        def f(m, *p, **kw):
            with g.grupo(m @ M((0, 0, 0.17), esc=CAB) @ m.inverted()):
                with g.grupo() as gg:
                    orig(m, *p, **kw)
                if kw.get("humor") == "susto":  # no susto a sobrancelha subia para dentro da dobra da touca
                    desce = k.Vector((m.to_3x3() @ k.Vector((0, -0.10, -0.13))))
                    for o in gg.objs:
                        if o.name.startswith("Sobrancelha"):
                            o.matrix_world = M(tuple(desce)) @ o.matrix_world
        return f
    setattr(g, nome, nova(getattr(g, nome)))


def valor(txt, alto, giro=0, de=(196, 255, 90), para=(24, 190, 60)):
    """O dinheiro que sobe na tela: letra gorda, verde, com borda branca e tinta em volta."""
    q = 2; f = ImageFont.truetype(k.a.FONTE, int(alto * q)); b = int(alto * q * 0.075)
    x0, y0, x1, y1 = f.getbbox(txt, stroke_width=b * 2); W, H = x1 - x0 + 40, y1 - y0 + 40 + b * 2
    p = (20 - x0, 20 - y0); im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((p[0], p[1] + b), txt, font=f, fill=a.TINTA, stroke_width=b * 2, stroke_fill=a.TINTA)
    d.text(p, txt, font=f, fill=a.TINTA, stroke_width=b * 2, stroke_fill=a.TINTA)
    d.text(p, txt, font=f, fill=(255, 255, 255), stroke_width=int(b * 0.8), stroke_fill=(255, 255, 255))
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).text(p, txt, font=f, fill=255)
    t = np.linspace(0, 1, H)[:, None, None]; g_ = np.broadcast_to(np.array(de, np.float32) * (1 - t) + np.array(para, np.float32) * t, (H, W, 3))
    im.paste(a._img(g_), (0, 0), m)
    im = im.rotate(giro, Image.BICUBIC, expand=True); im = im.crop(im.getbbox())
    return im.resize((im.width // q, im.height // q), Image.LANCZOS)


NOME = None  # "pt" ou "en": a capa sai com o nome do jogo no lugar da frase


def com_nome(im, larg, lado):
    v = k.logo(larg, "esq" if lado == "esq" else "dir", NOME)
    im.alpha_composite(v, (26 if lado == "esq" else 1920 - v.width - 26, 14))
    return im


def diamante(m):
    """Diamante lapidado de brinquedo: cada face com um azul, para ler de longe."""
    n = 8; r = lambda R, z, f=0.0: [(R * math.cos((i + f) * math.tau / n), R * math.sin((i + f) * math.tau / n), z) for i in range(n)]
    v = r(0.60, 0.40) + r(1.0, 0.0, 0.5) + [(0, 0, -1.02)]
    faces = {0: [tuple(range(n))], 1: [], 2: [], 3: []}
    for i in range(n):
        j = (i + 1) % n
        faces[1 + i % 2].append((i, n + i, j)); faces[3 if i % 2 else 0].append((n + i, n + j, j)); faces[1 + (i + i // 3) % 3].append((n + j, n + i, 2 * n))
    for q, cor in ((0, (176, 244, 255)), (1, (84, 214, 255)), (2, (34, 160, 246)), (3, (132, 236, 255))):
        e.objeto("Diamante", v, faces[q], mat(cor, 0.12, verniz=1.0, brilho=0.12), m, liso=False)


def sem_verde():
    """A grama não joga verde na pele."""
    import bpy
    for o in bpy.context.scene.objects:
        if o.name.startswith("Chao"):
            o.visible_diffuse = False


def dia(rnd):
    sem_verde()
    for x, y, z, t in ((-60, 130, 40, 22), (-16, 150, 62, 20), (40, 130, 48, 26), (86, 140, 30, 20)):
        c.nuvem((x, y, z), t, rnd, (255, 255, 255), 0.35)
    e.ceu([(0.45, (150, 226, 255)), (0.68, (60, 172, 255)), (1, (16, 96, 240))], ambiente=(200, 220, 255), forca=0.95)
    e.sol((-0.55, -0.75, 1.15), 3.0, (255, 240, 216), 5)


def roubo():
    T = (1920, 1080)
    e.nova_cena()
    rnd = random.Random(11)
    c.ladrilho(-80, 80, -14, 90, 5, (112, 220, 84), (86, 196, 70), aspereza=0.9)
    e.modelo("Casa3", (-15, 34, 0.2), giro=14, esc=1.35, brilho=3)
    c.muro(-84, 84, 46)
    for x, y, n, s in ((15, 34, "ArvoreRedonda", 1.7), (30, 36, "ArvoreFlorida", 1.7), (-36, 36, "ArvoreRedonda", 1.9)):
        e.modelo(n, (x, y, 0), giro=rnd.uniform(0, 360), esc=s)
    lad = g.ladrao(k.FUGA, humor="rindo", olhar=(-0.35, 0.1), giro_cabeca=(-8, 8, -14), matriz=M((1.55, 0, 0), (0, 0, 6)), saco_em=M((2.30, 0.95, 3.0), (4, 20, 6), 1.62), saco_kw=dict(notas=11))
    pol = g.policial(matriz=M((-3.2, 2.6, -0.42), (0, 0, 24), 1.08), bigode=(80, 46, 26), giro_cabeca=(-14, 4, 4), olhar=(0.7, 0.1))
    with g.grupo() as n:
        for p, r, l in (((-0.45, -1.2, 1.55), (40, 14, 25), 1.0),):
            g.nota(M(p, r), dobra=0.65, larg=l, alto=l / 2, giro=rnd.uniform(0, 6))
    dia(rnd)
    e.painel((-3.6, -6.2, 6.6), (1.8, 0, 3.6), 640, (255, 240, 226), 2.6)
    e.painel((6.8, 4.0, 6.0), (2.0, 0, 4), 1300, (255, 246, 226), 2.4, lad)
    e.painel((-2.8, 6.0, 7.0), (1.6, 0, 4), 1100, (150, 220, 255), 2.4, lad)
    e.painel((-7.5, 8.0, 7.0), (-3, 2.6, 4), 1200, (255, 246, 226), 3.0, pol)
    e.camera((0.35, -7.7, 2.3), (0.35, 0, 3.75), lente=27, giro=-4, foco=(1.7, 0, 3.8), abertura=1.4)
    fundo, f2, f1 = k.camadas("roubo", T, 40, [pol, lad + n.objs])
    im = a.vivo(a.cena(fundo, [(f2, 11), (f1, 14)], fuga=(0.5, 0.55), forca=0.05, vinheta=0.12), 1.2, 0.2)
    if NOME:
        return com_nome(im, 760, "esq")
    v = valor("+$1.000.000", 172, 6)
    im.alpha_composite(v, (36, 14))
    return im


def invasao():
    T = (1920, 1080)
    e.nova_cena()
    rnd = random.Random(8)
    c.ladrilho(-80, 80, -14, 90, 5, (112, 220, 84), (86, 196, 70), aspereza=0.9)
    e.modelo("Casa3", (15, 34, 0.2), giro=-14, esc=1.35, brilho=3)
    c.muro(-84, 84, 46)
    for x, y, n, s in ((-15, 34, "ArvoreFlorida", 1.7), (-31, 36, "ArvoreRedonda", 1.8), (37, 38, "ArvoreRedonda", 1.8)):
        e.modelo(n, (x, y, 0), giro=rnd.uniform(0, 360), esc=s)
    h, montinho = c.monte(3.2, 3.4, 4.6, 2.0, rnd, 900, 60)
    with g.grupo() as dono:
        g.ladrao(k.DONO, humor="susto", olhar=(-0.6, -0.15), giro_cabeca=(-4, 6, -20), matriz=M((3.05, 1.7, h(3.05, 1.7) - 0.15), esc=1.12))
    with g.grupo() as v1:
        verde = e.listrado((40, 200, 120), (236, 255, 240), 0.62, 0.62, fase=0.1)
        g.ladrao(k.CARREGA, humor="rindo", olhar=(0.35, 0.05), giro_cabeca=(-6, -6, 14), matriz=M((-2.75, -0.7, 0), (0, 0, -34), 1.08), camisa=verde, touca=(236, 60, 120), pele=g.PELE2, cabelo=(34, 24, 24), tenis=(255, 205, 50), calca=(70, 50, 130), luva=(48, 44, 66))
        diamante(M((-2.62, -2.15, 2.78), (20, -8, 12), 1.02))
    with g.grupo() as n:
        for p, r, l in (((0.35, -0.6, 6.15), (10, -30, 20), 1.0), ((-5.6, -0.8, 1.7), (-20, -20, 15), 1.1)):
            g.nota(M(p, r), dobra=0.65, larg=l, alto=l / 2, giro=rnd.uniform(0, 6))
    dia(rnd)
    e.painel((0.2, -8.0, 6.0), (0, 0, 3.6), 520, (255, 240, 226), 3)
    e.painel((-7.0, 4.6, 6.5), (-2.5, 0, 4), 1300, (255, 246, 226), 2.4, v1.objs)
    e.painel((8.5, 6.5, 8.0), (3.6, 1.7, 4), 1400, (150, 220, 255), 2.6, dono.objs)
    e.camera((0.1, -9.0, 3.0), (0.3, 0, 3.75), lente=27, giro=3, foco=(-2, -0.6, 4), abertura=1.6)
    fundo, f2, f1 = k.camadas("invasao", T, 40, [dono.objs, v1.objs + n.objs])
    return a.vivo(a.cena(fundo, [(f2, 11), (f1, 14)], forca=0, vinheta=0.12), 1.2, 0.2)


def natal():
    """O Ladrão Noel foge abraçado no presentão e o policial vem atrás, com neve em tudo: a primeira da página até 6 de janeiro."""
    T = (1920, 1080)
    e.nova_cena()
    rnd = random.Random(21)
    branco = mat((246, 250, 255), 0.9, relevo=0.5, grao=2)
    c.ladrilho(-80, 80, -14, 90, 5, (240, 247, 255), (214, 230, 252), aspereza=0.9)
    e.modelo("Casa3", (-16, 34, 0.2), giro=14, esc=1.35, brilho=3, cores={"Telha": branco, "Telhado": branco, "Ridge": branco, "Arbusto": branco})
    c.muro(-84, 84, 46)
    e.caixa("NeveMuro", (170, 1.9, 0.9), (0, 46, 5.7), branco, canto=0.4)
    e.modelo("ArvoreNatal", (2.6, 36, 0), esc=0.62, brilho=5)
    e.modelo("BonecoNeve", (-7.4, 22, 0), giro=14, esc=1.15)
    for x, y, s in ((25, 38, 1.5), (34, 34, 1.7), (-34, 38, 1.7)):
        e.modelo("Pinheiro", (x, y, 0), giro=rnd.uniform(0, 360), esc=s)
    c.flocos(rnd, ((-26, 26), (4, 44), (0, 24)), 420)
    with g.grupo() as lad:
        listra = e.listrado((222, 34, 50), (255, 250, 246), 0.62, 0.6, fase=0.1)
        g.ladrao(k.CARREGA, touca="natal", humor="rindo", olhar=(0.3, 0.05), giro_cabeca=(-6, -6, 14), matriz=M((-2.0, -0.4, 0), (0, 0, -34), 1.06), camisa=listra, tenis=(40, 40, 54))
        g.presente(M((-1.85, -2.05, 2.0), (12, -8, 16)), 1.42, (26, 168, 84), (255, 206, 60))
    pol = g.policial(matriz=M((3.35, 2.4, -0.3), (0, 0, -24), 1.08), bigode=(80, 46, 26), giro_cabeca=(-14, -4, -4), olhar=(-0.7, 0.1))
    perto = c.flocos(rnd, ((-7, 7), (-5.2, 1.5), (-0.5, 8.5)), 90)
    dia(rnd)
    e.painel((0.2, -8.0, 6.0), (0, 0, 3.6), 520, (255, 240, 226), 3)
    e.painel((-7.0, 4.6, 6.5), (-1.9, 0, 4), 1200, (255, 246, 226), 2.4, lad.objs)
    e.painel((7.8, 8.0, 7.0), (3.3, 2.4, 4), 1300, (150, 220, 255), 3.0, pol)
    e.camera((0.1, -8.7, 2.6), (0.35, 0, 3.92), lente=26.5, giro=4, foco=(-1.8, -0.6, 4), abertura=1.5)
    fundo, f2, f1, neve = k.camadas("natal2", T, 40, [pol, lad.objs, perto])
    im = a.cena(fundo, [(f2, 11), (f1, 14)], forca=0, vinheta=0.12)
    limpo = Image.new("L", T, 255)  # nenhum floco na frente dos rostos e das mãos
    for caixa_ in ((330, 60, 960, 620), (1080, 200, 1620, 740), (160, 570, 330, 820), (1470, 670, 1740, 890)):
        ImageDraw.Draw(limpo).ellipse(caixa_, fill=0)
    neve.putalpha(ImageChops.multiply(neve.getchannel("A"), limpo))
    im.alpha_composite(a.macio(neve, 1.6))
    im = a.vivo(im, 1.2, 0.2)
    if NOME:
        return com_nome(im, 760, "dir")
    v = valor("NATAL!", 190, -5, (255, 120, 100), (214, 16, 44))
    im.alpha_composite(v, (1920 - v.width - 60, 16))
    return im


if __name__ == "__main__":
    ar = sys.argv[1:]
    k.RASCUNHO = "--rascunho" in ar
    k.MONTAR = "--montar" in ar  # só o acabamento, com as camadas que já estão em CAPA_TMP
    NOME = next((x.split("=")[1] for x in ar if x.startswith("--nome=")), None)
    nome = [x for x in ar if not x.startswith("--")][0]
    im = {"roubo": roubo, "invasao": invasao, "natal": natal}[nome]().convert("RGB")
    arquivo = "pagina_noel.png" if nome == "natal" else f"pagina_{nome}.png"
    if NOME:
        arquivo = arquivo.replace(".png", f"_{NOME}.png")
    p = os.path.join(k.TMP, f"r_pagina_{nome}.png") if k.RASCUNHO else os.path.join(HERE, arquivo)
    im.save(p, optimize=True)
    print("gravado", p)
