"""
Os oito desenhos da senha do dia (o porco da praça): coxinha, pastel, pombo, diamante, chave, colher, máscara e nota. Um é bem diferente do outro
pela forma, não só pela cor: tem criança que não distingue cores. Saída: avenida/art/icons/Senha<Nome>.png, 256 x 256, fundo transparente.

  python3 avenida/art/desenhos_senha.py                 # todos
  python3 avenida/art/desenhos_senha.py SenhaChave      # só esses
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import desenhos_base as d  # noqa: E402
import desenhos_coisas as coisas  # noqa: E402
import desenhos_turma as turma  # noqa: E402


def de(nome, faz, rot=(0, 0, 0), vista=(0, 0.1, 1)):
    def figura():
        m = d.Figura(nome, vista)
        with m.em(rot=rot):
            faz(m)
        return m
    return figura


def diamante(m):
    coisas.diamante(m)
    coisas.brilho_de_pedra(m, 1.55, 1.42, 2.4, 0.62)


ICONS = {
    "SenhaCoxinha": de("coxinha", coisas.coxinha, (0, 0, -6), (0, 0.14, 1)),
    "SenhaPastel": de("pastel", coisas.pastel, (0, 0, 16), (0, 0.12, 1)),
    "SenhaPombo": de("pombo", turma.pombo, (0, -36, 0), (0, 0.12, 1)),
    "SenhaDiamante": de("diamante", diamante, (0, 12, 0), (0, 0.3, 1)),
    "SenhaChave": de("chave", coisas.chave, (0, 0, -43), (-0.12, 0.16, 1)),
    "SenhaColher": de("colher", coisas.colher, (0, 0, -40), (0, 0.1, 1)),
    "SenhaMascara": de("mascara", coisas.mascara, (0, 0, 9), (0, 0.06, 1)),
    "SenhaNota": de("nota", coisas.nota, (0, 0, 8), (0, 0.08, 1)),
}

if __name__ == "__main__":
    for nome in sys.argv[1:] or ICONS:
        d.fotografa(ICONS[nome](), os.path.join(d.base.OUT, nome + ".png"), 256, 13)
        print("ok", nome)
