"""O nome em inglês dos prédios que já estão no jogo com a letra 3D só em português: quatro lojinhas e o Museu do Sol.

  NomePadariaEn, NomeRelojoariaEn    só as letras, na placa do prédio
  NomeMuseuEn                        as letras e os soizinhos creme do salão, que no prédio moram na mesma peça das letras
  NomeSorveteriaEn, NomeBrinquedosEn a placa inteira, que abraça a de sempre: ali o coco e os cubos estão fundidos com a fachada

O prédio que já está no Roblox não muda. Quem lê em inglês deixa de ver a letra antiga (o atributo Covers da âncora, builder/nomes_ingles.py) e
vê esta no lugar, na mesma cor e no mesmo acendimento da noite. Quem lê em português não vê nada daqui: todo rótulo termina em En
(Shared/SignRules). Sem o modelo (ID 0) o nome de sempre continua para todos. O texto é o do Strings, em inglês (tests/test_ingles.py
confere). O nome do Arcade é igual nos dois idiomas.
Cada um é desenhado no frame do prédio dele: a Fachada<Loja> (Lojinhas.py) ou o MuseuPredio (Museu.py).

Rodar: python3 avenida/art/blender/build_all.py NomesIngles"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402
import Lojinhas as loja  # noqa: E402
import LojinhasKit as k  # noqa: E402
import Museu as museu  # noqa: E402
from LojinhasKit import arco  # noqa: E402

EN = "En"
LIMITE = 2500
ABRACA = .05  # o quanto a placa nova passa da antiga, em volta e atrás: de lado também só se vê a nova
TEXTOS = {"Padaria": "BREAD & CHAT", "Sorveteria": "COCO CHILL", "Brinquedos": "HOP-HOP", "Relojoaria": "WATCHES", "Museu": "SUN MUSEUM"}


def modelo(nome, view=(-.35, .12, -1)):
    return lp.Model(f"Nome{nome}En", limit=LIMITE, view=view, sharp=lp.math.radians(46))


def padaria():
    m = modelo("Padaria")
    k.nome(m, TEXTOS["Padaria"], 1.36, (0, -.13), lingua=EN, vao=.15, cor=loja.BRANCO)
    m.pivot()
    return m


def relojoaria():
    m = modelo("Relojoaria")
    k.nome(m, TEXTOS["Relojoaria"], 1.36, lingua=EN, larg=.33, vao=.8, cor=loja.C("FFE3A0"), serifa=.3, afina=.85, ponta=2, pares=dict(WA=-.42, AT=-.22, TC=-.34, CH=-.16, ES=-.16))
    m.pivot()
    return m


def sorveteria():
    """A placa rosa de borda creme, um dedo mais grossa: tampa o miolo dos cocos (fundido com o verde da vitrine) e repete o leque de cada ponta."""
    m = modelo("Sorveteria")
    frente = .3  # o que sobra da antiga à vista chega a 3,40: a cara desta fica em 3,46
    w = k.PLACA_W + frente
    onde = k.letreiro(m, TEXTOS["Sorveteria"], loja.ROSA, loja.NATA, contorno=k._encolhe(k.ccw(k.contorno_placa(1.28, 4)), -ABRACA), alt=1.62, larg=.5,
                      espessura=.42 + frente + ABRACA, frente=frente, lingua=EN, cor=loja.BRANCO, estica=1.0)
    for ch, u in onde:  # o O é um coco aberto
        if ch == "O":
            k.placa(m, "CocoEn", loja.CHOCOLATE, arco(0, 0, 1.0, 0, 360, 14, .92), w - .02, w + .14, pos=(u, k.PLACA_V))
            k.meia_bola(m, "AguaEn", loja.TURQUESA, .42, (u, k.PLACA_V, w + .14), alto=.1, seg=10)
    for s in (-1, 1):
        for i in range(5):
            k.placa(m, "LequeEn", loja.TURQUESA, [(0, 0), *arco(1.32, 0, .4, -70, 70, 2)], w - .02, w + .2, pos=(s * 10.0, k.PLACA_V - .72), giro=90 + (i - 2) * 34)
    m.pivot()
    return m


def brinquedos():
    """A prancha azul com um cubo por letra, cada um pulando para um lado: grossa o bastante para engolir os cubos de sempre."""
    m = modelo("Brinquedos")
    w = 3.34  # a cara da prancha: os cubos antigos chegam a 3,28
    k.placa(m, "PranchaEn", loja.AZULAO, k._encolhe(k.ccw(k.contorno_placa(.7, 3)), -ABRACA), k.PLACA_W - .61 - ABRACA, w, pos=(0, k.PLACA_V), costas=True)
    m.separate("LetraEn")
    m.letreiro = []
    cores = [(loja.VERMELHO, "VermelhoEn"), (loja.AMARELO, "AmareloEn"), (loja.VERDE, "VerdeEn"), (loja.C("FF8A2A"), "LaranjaEn")]
    n = 0
    for i, ch in enumerate(TEXTOS["Brinquedos"]):
        u, gira, sobe = (i - 3) * 2.95, (5, -5, 4, -4)[i % 4], (.07, -.07)[i % 2]
        if ch == "-":
            m.letreiro += k.letras(m, "-", 1.5, (u, k.PLACA_V, w - .03), larg=.42, fundo=.25, cor=loja.BRANCO, rotulo="LetraEn")
            continue
        cor, nome = cores[n % 4]
        n += 1
        k.placa(m, nome, cor, k.ret(-1.05, 1.05, -1.05, 1.05, .28, 1), w - .05, w + .33, borda=.1, pos=(u, k.PLACA_V + sobe), giro=gira)
        m.letreiro += k.letras(m, ch, 1.42, (u, k.PLACA_V + sobe * .6, w + .31), larg=.39, fundo=.24, cor=loja.BRANCO, rotulo="LetraEn", pulo=lambda _, g=gira: (0, g))
    m.pivot()
    return m


class SoCreme:
    """Desenha em `m`, como LetraEn, só o que o Museu.py pinta com o rótulo Letra2: os soizinhos dos quadros e da placa da exposição."""

    def __init__(self, m):
        self.m = m

    def __getattr__(self, forma):
        def desenha(nome, *a, **kw):
            if nome == "Letra2":
                getattr(self.m, forma)("LetraEn", *a, **kw)
        return desenha


def museu_do_sol():
    m = modelo("Museu", view=(.35, .12, 1))
    m.add("LetraEn", museu.LETRA, museu.letreiro, lp.place((-.1, 13.7, 2.42), (0, 180, 0)), texto=TEXTOS["Museu"], tam=3.4, fundo=.36, passos=5)
    museu.salao(SoCreme(m))
    m.pivot()
    return m


def build():
    return [padaria(), sorveteria(), brinquedos(), relojoaria(), museu_do_sol()]


if __name__ == "__main__":
    lp.run(build)
