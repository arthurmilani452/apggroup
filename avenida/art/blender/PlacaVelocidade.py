"""A placa da VELOCIDADE MÍNIMA para roubar (Config.SpeedGate), ao lado da porta de cada loja da zona 2 em diante, em cima da plaquinha do cartão.

  PlacaVelocidade   a placa redonda de trânsito com asinhas nos lados: o aro gordo, o rosto claro e liso onde a tela põe o número e, por trás, o
                    suporte. Frente para -Z; o meio das COSTAS é o zero. 4,3 x 3,1 x 0,45, até 1.100 triângulos.
      Aro           a tela pinta: verde para quem já corre o bastante, vermelho para quem ainda não
      Rosto, Borda, Asa, Asa2, Suporte

Rodar: python3 avenida/art/blender/build_all.py PlacaVelocidade"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)

import LojinhasKit as k  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Peca, Q  # noqa: E402

LIMITE = 1100
RAIO = 1.55  # da beirada clara
ROSTO = 1.12  # do disco liso do número
FUNDO = 0.45

VERMELHO, CLARO, CLARO2, NOITE, OURO, OURO2 = C("E2362F"), C("FFF6E2"), C("EFE3CB"), C("2A3358"), C("FFC634"), C("F29A1F")


def disco(q, nome, cor, perfil, seg=23, material="", topo=False):
    """Um torno deitado, com o eixo saindo da parede."""
    q.aberta(nome, cor, k.shape_torno, (0, 0, 0), (90, 0, 0), material=material, perfil=perfil, seg=seg, topo=topo)


def placa():
    m = Peca("PlacaVelocidade", LIMITE, view=(0.5, 0.25, -1.4))
    q = Q(m, (0, 0, 0), (0, 180, 0))
    disco(q, "Suporte", NOITE, [(0.95, 0.0), (0.95, 0.12)], 16)
    disco(q, "Borda", CLARO2, [(1.2, 0.08), (RAIO - 0.05, 0.08), (RAIO, 0.15), (RAIO - 0.02, 0.26), (RAIO - 0.12, 0.31)])
    disco(q, "Aro", VERMELHO, [(RAIO - 0.11, 0.27), (RAIO - 0.13, 0.37), (RAIO - 0.2, 0.43), (ROSTO + 0.1, 0.43), (ROSTO + 0.01, 0.37), (ROSTO, 0.31)])
    disco(q, "Rosto", CLARO, [(ROSTO + 0.01, 0.33), (ROSTO * 0.6, 0.345), (0, 0.35)])
    # as asinhas: três penas gordas de cada lado, da de cima (comprida) à de baixo, e a bolinha de ouro que as prende
    for s in (-1, 1):
        for i, (comp, y, giro, cor) in enumerate(((0.86, 0.46, 33, CLARO), (0.72, 0.14, 15, CLARO2), (0.54, -0.16, -4, CLARO))):
            f = Q(q, (s * (RAIO - 0.2), y, 0.17 - i * 0.03), (0, 0, s * giro))
            f.sphere("Asa" if i != 1 else "Asa2", cor, 1.0, (s * comp * 0.62, 0, 0), scale=(comp * 0.72, 0.27 - i * 0.02, 0.14), segments=8, rings=5)
        q.sphere("Presilha", OURO, 0.2, (s * (RAIO - 0.06), 0.1, 0.2), scale=(1, 1.25, 0.8), segments=8, rings=4, material="Metal")
    # os dois parafusos, em cima e embaixo da beirada
    for s in (-1, 1):
        q.aberta("Presilha", OURO2, k.shape_torno, (0, s * (RAIO - 0.17), 0.4), (90, 0, 0), material="Metal", perfil=[(0.11, 0.0), (0.1, 0.05), (0.05, 0.08), (0, 0.085)], seg=8)
    m.pivot()
    return m


def build():
    return [placa()]


if __name__ == "__main__":
    lp.run(build)
