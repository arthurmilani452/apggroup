"""Os letreiros em inglês das casas por dentro (CasaDentroA e CasaDentroB, que já estão no jogo com a letra só em português).

  CasaDentro1En  O BARRACO: COME BACK RICH, NOT STOLEN, THE PLAN, MY RESUME, FRAGILE, CROOK'S BANK e SKY no fim da amarelinha
  CasaDentro2En  A CASINHA DA VÓ: TAKE A SWEATER!, GRANNY'S SAVINGS, DON'T TELL GRANNY, HEIST CLUB / NO COPS ALLOWED e HEIST no plano
  CasaDentro3En  O SOBRADO: HOME SWEET / HEIST no neon e a placa STOP
A CasaDentro4 não tem nada escrito.

A casa não muda. A tela de quem joga em inglês põe este modelo por cima, no mesmo quadro (StarterPlayerScripts/HomeInside); sem ele (ID 0) fica a
letra de sempre. Lá a letra mora na mesma peça de outros desenhos da mesma cor, então cada uma ganha uma folha rente da cor do fundo
(TampaEn) e a frase nova por cima (LetraEn), na mesma letra, na mesma cor e no mesmo espaço.

Rodar: python3 avenida/art/blender/build_all.py CasasIngles"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402
import CasaDentroA as a  # noqa: E402
import CasaDentroB as b  # noqa: E402
from CasaDentroA import Kit, letters, rect, soft, wall  # noqa: E402

LIMITE = 3000
RENTE = .02  # a folha fica este tanto na frente da letra antiga, e a letra nova este tanto na frente da folha


class Medida:
    """Um Kit que não desenha: guarda os pontos da letra, para saber onde ela acaba."""

    def __init__(self):
        self.pontos = []

    def at(self, *_, **__):
        return self

    def faces(self, _, __, loops, *___):
        self.pontos += [p[:2] for loop in loops for p in loop]


def caixa(texto, size, **kw):
    k = Medida()
    letters(k, "", None, texto, size, **kw)
    xs, ys = zip(*k.pontos)
    return min(xs), min(ys), max(xs), max(ys)


def troca(k, velho, novo, fundo, cor, size, pos, rot=(0, 0, 0), folga=.14, tol=.016, linhas=None):
    """Tampa a frase `velho` (como a casa a desenha: o mesmo tamanho e lugar) e escreve `novo` no meio do mesmo espaço, sem passar da largura dela.
    linhas: as linhas do papel que a folha tampou (a cor, os x e os y delas), para o quadriculado não falhar atrás da frase."""
    x0, y0, x1, y1 = caixa(velho, size)
    q = k.at(pos, rot)
    w, h = x1 - x0 + 2 * folga, y1 - y0 + 2 * folga
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    q.decal("TampaEn", fundo, soft(rect(w, h, cx, cy), min(folga, .3), 2), RENTE)
    if linhas:
        risco, xs, ys = linhas
        for x in xs:
            q.decal("TampaEn", risco, rect(.05, h, x, cy), RENTE + .005)
        for y in ys:
            q.decal("TampaEn", risco, rect(w, .05, cx, y), RENTE + .005)
    u0, v0, u1, v1 = caixa(novo, size, tol=tol)
    k_ = min((x1 - x0) / (u1 - u0), (y1 - y0) / (v1 - v0), 1.15)
    letters(q, "LetraEn", cor, novo, size * k_, pos=(cx - k_ * (u0 + u1) / 2, cy - k_ * (v0 + v1) / 2, 2 * RENTE), tol=tol)


def casa1():
    m = lp.Model("CasaDentro1En", limit=LIMITE, sharp=lp.ORGANIC_ANGLE, view=(.1, .5, 1))
    k = Kit(m)
    troca(wall(k, "front"), "SÓ VOLTE RICO", "COME BACK RICH", a.PAINT, a.WHITE, 2.5, (0, 12.0, .05), (0, 0, 2))
    tv = k.at((23.5, 0, -5.9), (0, -90, 0))
    troca(tv, "NÃO É", "NOT", a.CARD, a.INK, 1.5, (-1.95, 1.75, 1.93), (0, 0, 2), folga=.05)
    troca(tv, "ROUBADO", "STOLEN", a.CARD, a.RED, 1.65, (1.15, 1.75, 1.93), (0, 0, 2), folga=.05)
    plano = wall(k, "right").at((-6.0, 11.4, .42), (0, 0, 1.6), .82)
    troca(plano, "O PLANO", "THE PLAN", a.BLUE, a.WHITE, 1.35, (-.6, 2.35, .19), folga=.08, linhas=(lp.rgb(96, 146, 214), (-1.4, .6), (-.35,)))
    troca(wall(k, "left").at((11.6, 9.6, .4), (0, 0, -1.2)), "MEU CURRÍCULO", "MY RESUME", a.PAINT, a.WHITE, 1.9, (0, 3.4, .04), folga=.08)
    troca(k, "FRÁGIL", "FRAGILE", a.LWOOD, a.RED, 1.6, (14.2, .2, -17.4), (-90, .5, 0), folga=.05, tol=.02)
    troca(k.at((.6, 0, -28.6), (0, 16, 0)), "CÉU", "SKY", a.SLAB, a.YELLOW, 2.7, (0, .1, .5), (-90, 0, 0))
    # a placa roxa em cima do cofre: a folha tampa a placa inteira, e a letra tem o contorno escuro da outra
    q = k.at((0, 10.1, a.Z0 + .5), (0, 0, -1.6))
    q.decal("TampaEn", lp.rgb(74, 30, 104), soft(rect(15.5, 2.9), .65, 3), .26 + RENTE)
    letters(q, "TampaEn", a.INK, "CROOK'S BANK", 3.2, pos=(0, -.14, .26 + 2 * RENTE), tol=.02, bold=.13)
    letters(q, "LetraEn", lp.rgb(255, 246, 224), "CROOK'S BANK", 3.2, pos=(0, -.12, .28 + 3 * RENTE))
    m.pivot()
    return m


def casa2():
    m = lp.Model("CasaDentro2En", limit=LIMITE, sharp=lp.ORGANIC_ANGLE, view=(.1, .5, 1))
    k = Kit(m)
    troca(wall(k, "front"), "LEVA O CASAQUINHO!", "TAKE A SWEATER!", a.WHITE, a.RED, 3.0, (0, 12.6, .09), (0, 0, -1.5), folga=.1)
    troca(k.at((0, 17.7, a.PORTAL + 1.0), (3, 0, 1.2)), "COFRINHO DA VÓ", "GRANNY'S SAVINGS", a.WHITE, a.RED, 3.0, (0, -.08, .35), folga=.06, tol=.014)
    ninho = k.at((21.4, 0, -36.2), (0, -52, 0))
    troca(ninho, "NÃO CONTE À VÓ", "DON'T TELL GRANNY", a.RED, a.WHITE, .98, (0, 6.05, 2.26), folga=.08, tol=.02)
    clube = k.at((-18.4 + 2.6, 9.4 + 1.55, -35.4 + .32), (0, 0, -3))
    troca(clube, "CLUBE DO ASSALTO", "HEIST CLUB", a.WOOD, a.WHITE, 1.32, (0, .42, .18), folga=.05, tol=.018)
    troca(clube, "POLÍCIA NÃO ENTRA", "NO COPS ALLOWED", a.WOOD, a.YELLOW, .94, (0, -.72, .18), folga=.05, tol=.02)
    plano = wall(k, "right").at((-9.45, 10.5, 0), (0, 0, 0), .88).at((1.6, 0, .12), (0, 0, -2))
    troca(plano, "GOLPE", "HEIST", a.BLUE, a.WHITE, 1.5, (1.9, 2.75, .04), (0, 0, 3), folga=.08)
    m.pivot()
    return m


def casa3():
    m = b.Cena("CasaDentro3En", LIMITE, (.15, .5, 1))
    with m.em((0, 14.1, -41.6)):  # o miolo do painel mais grosso, por dentro do aro roxo: engole os canos de neon da outra frase
        m.mole("TampaEn", b.INK, (14.0, 6.2, .6), pos=(0, 0, .52), r=1.3, bevel=.1, steps=3, seg=1)
        b.neon_texto(m, "LetraEn", b.CIANO, "HOME SWEET", (0, 1.1, .98), 1.5, .12, gap=.22)
        b.neon_texto(m, "Pisca_LetraEn", b.c(236, 34, 112), "HEIST", (0, -2.75, 1.03), 2.9, .21)
    with m.em((0, 0, 0), (0, 180, 0)), m.em((13.4, 9.4, .2)):  # a placa da rua, na parede da porta (some com ela)
        frente = (0, 0, 1)
        m.cru("Frente_TampaEn", b.RED, [[(3.2 * math.cos(math.pi * (n + .5) / 4), 3.2 * math.sin(math.pi * (n + .5) / 4), .27 + RENTE) for n in range(8)]], frente, weld=0)
        alto, vao, z = 1.55, .27, .27 + 2 * RENTE
        x = -alto * (sum(b.TUBOS[ch][0] for ch in "STOP") + 3 * vao) / 2
        for ch in "STOP":
            largo, linhas = b.TUBOS[ch]
            for linha in linhas:
                for (u, v), (s, t) in zip(linha, linha[1:]):
                    n = math.hypot(s - u, t - v)
                    p, q = .16 * (s - u) / n, .16 * (t - v) / n
                    x0, y0, x1, y1 = x + alto * u - p * .8, alto * (v - .5) - q * .8, x + alto * s + p * .8, alto * (t - .5) + q * .8
                    m.cru("Frente_LetraEn", b.WHITE, [[(x0 - q, y0 + p, z), (x1 - q, y1 + p, z), (x1 + q, y1 - p, z), (x0 + q, y0 - p, z)]], frente, weld=0)
            x += alto * (largo + vao)
    m.pivot()
    return m


def build():
    return [casa1(), casa2(), casa3()]


if __name__ == "__main__":
    lp.run(build)
