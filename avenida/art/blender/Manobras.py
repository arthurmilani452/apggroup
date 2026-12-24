"""
Andar de skate, animado no Blender (Task 112): parado com o pé no chão, remada, deslize, curva, pulo, mão na prancha, pouso, freada e subir no skate.
Usa as curvas do golpes_rig.py (Bezier, Back, Bounce...) com controles próprios: em vez de girar cada junta, a animação diz onde pisa cada pé, para onde vai o
quadril e o que a prancha faz. Saem as curvas dos controles, reduzidas, em src/ReplicatedStorage/Shared/SkateMoves.luau; quem dobra as pernas é o jogo, na
hora (Shared/SkateRules), então o pé pisa certo em boneco de qualquer tamanho e com a prancha inclinada.

    python3 avenida/art/blender/Manobras.py                          assa tudo e grava o SkateMoves.luau
    python3 avenida/art/blender/Manobras.py --blend=manobras.blend   grava também o arquivo do Blender, com uma ação por movimento
    python3 avenida/art/blender/build_all.py Manobras                o mesmo que a primeira

Um quadro: k(segundo, jeito de chegar, canais). Tudo no quadro da prancha parada: origem no chão embaixo do meio dela, -Z para onde anda, +X direita, Y cima.
  B   a prancha: nariz para cima, volta (+ esquerda), tombo (+ esquerda), em graus; Bp o lugar dela; Bv em volta de que ponto do comprimento ela gira;
      Dk o tombo só da lixa (as rodas ficam no chão)
  H   o quadril: curva para trás (+) ou para a frente (-), volta e tombo; P o lugar dele (altura do chão). W cintura, N pescoço
  RF, LF  onde pisa cada pé (x, altura, z); Ro, Lo  1 = na prancha (a altura conta da lixa), 0 = no chão; Rt, Lt  ponta do pé (- sobe o calcanhar) e a volta
  RS, LS  ombro (para a frente, giro do braço nele mesmo, abre para o lado); RE, LE cotovelo
Hit = o pé empurrando o chão (a poeira); Off = o pé já saiu do chão (a emenda da arrancada com a remada; na freada, o fim da faísca).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import golpes_rig as rig  # noqa: E402

TARGET = os.path.join(rig.AVENIDA, "src", "ReplicatedStorage", "Shared", "SkateMoves.luau")
CHANNELS = dict(B=3, Bp=3, Bv=1, Dk=1, H=3, P=3, W=3, N=3, RF=3, LF=3, Ro=1, Lo=1, Rt=2, Lt=2, RS=3, RE=1, LS=3, LE=1)
TURN = {"B", "Dk", "H", "W", "N", "Rt", "Lt", "RS", "RE", "LS", "LE"}  # graus; o resto em studs
BONES = dict(B="prancha", Bp="prancha", Bv="eixo", Dk="lixa", H="quadril", P="quadril", W="cintura", N="pescoco", RF="pe.R", LF="pe.L", Ro="pe.R", Lo="pe.L",
             Rt="pe.R", Lt="pe.L", RS="ombro.R", RE="cotovelo.R", LS="ombro.L", LE="cotovelo.L")
# quanto cada canal pode errar para sair com menos quadros
LOOSE = dict(B=1.2, Bp=0.02, Bv=0.02, Dk=0.8, H=1.2, P=0.02, W=1.8, N=2.5, RF=0.03, LF=0.03, Ro=0.03, Lo=0.03, Rt=3, Lt=3, RS=2.5, RE=3, LS=2.5, LE=3)
MOVES = {}


def k(t, ease="io", **channels):
    return dict(T=t, E=ease, **channels)


def move(name, length, keys, looped=False, **info):
    """Um movimento. O que se repete ganha os vizinhos dos dois lados, para a curva passar pela emenda sem tranco."""
    if looped:
        first, last = keys[0], [q for q in keys if q["T"] < length - 1e-6]
        keys = [dict(q, T=q["T"] - length) for q in last[-2:]] + last + [dict(q, T=q["T"] + length) for q in last[:2]]
        assert first["T"] == 0
    for channel in CHANNELS:
        assert any(channel in q for q in keys), (name, channel)
    MOVES[name] = dict(Length=length, Looped=looped, keys=keys, Lag=0, **info)


# ---------------------------------------------------------------------------
# em cima do skate: de lado, base baixa, a perna esquerda na frente
# ---------------------------------------------------------------------------
STILL = dict(B=(0, 0, 0), Bp=(0, 0, 0), Bv=0, Dk=0)
GLIDE = dict(STILL, H=(-14, -58, 0), P=(-0.3, 2.3, 0.02), W=(-10, 18, 0), N=(12, 36, 0), RF=(0.05, 0, 1.1), LF=(-0.06, 0, -1.02), Ro=1, Lo=1,
             Rt=(0, -84), Lt=(0, -58), RS=(8, -60, 60), RE=58, LS=(16, 34, -54), LE=36)

# DESLIZE: costura a rua. A prancha vai para um lado e o corpo cai para o outro; o joelho cede nas pontas e estica no meio
move("Glide", 2.4, [
    k(0, "sp", **dict(GLIDE, B=(0, -7, 0), Dk=0, P=(-0.22, 2.42, 0.02))),
    k(0.6, "sp", B=(0, 0, 0), Bp=(0.34, 0, 0), Dk=9, H=(-2, -62, 5), P=(-0.2, 2.14, 0.06), W=(-20, 24, 6), N=(16, 34, -6), RS=(30, -66, 84), RE=46, LS=(-6, 30, -34), LE=30, **{
        "RF": (0.05, 0, 1.1), "LF": (-0.06, 0, -1.02), "Ro": 1, "Lo": 1, "Rt": (0, -84), "Lt": (0, -58), "Bv": 0}),
    k(1.2, "sp", **dict(GLIDE, B=(0, 7, 0), Dk=0, P=(-0.3, 2.42, 0.02))),
    k(1.8, "sp", B=(0, 0, 0), Bp=(-0.34, 0, 0), Dk=-9, H=(-30, -56, -4), P=(-0.42, 2.1, -0.02), W=(-14, 12, -6), N=(26, 38, 6), RS=(24, -40, 34), RE=40, LS=(4, 60, -92), LE=62, **{
        "RF": (0.05, 0, 1.1), "LF": (-0.06, 0, -1.02), "Ro": 1, "Lo": 1, "Rt": (0, -84), "Lt": (0, -58), "Bv": 0}),
], looped=True)

# ---------------------------------------------------------------------------
# a remada: o corpo vira para a frente, o pé direito varre o chão e chuta para trás
# ---------------------------------------------------------------------------
STAND = dict(LF=(-0.1, 0, -0.62), Lo=1, Lt=(0, -14))  # o pé de apoio aponta para a frente
REACH = dict(STAND, H=(-22, -20, -9), P=(0.1, 1.92, -0.28), W=(-14, 14, 4), N=(26, 8, 2), RF=(1.02, 0, -0.62), Ro=0, Rt=(12, -8), RS=(-50, 0, 34), RE=50, LS=(58, 0, -30), LE=66)
SWEEP = dict(STAND, H=(-30, -26, -8), P=(0.12, 1.9, -0.46), W=(-14, -4, 4), N=(36, 24, 0), RF=(1.08, 0, 0.72), Ro=0, Rt=(-34, -14), RS=(34, 0, 14), RE=54, LS=(-24, 10, -52), LE=40)
KICK = dict(STAND, H=(-36, -34, -4), P=(0.06, 2.2, -0.5), W=(-10, -14, 0), N=(38, 40, 0), RF=(0.98, 0.78, 1.66), Ro=0, Rt=(-74, -24), RS=(76, 0, 12), RE=40, LS=(-34, 20, -92), LE=22)
PASS = dict(STAND, H=(-24, -26, -6), P=(0.08, 2.16, -0.36), W=(-12, 0, 2), N=(28, 20, 0), RF=(0.98, 0.66, 0.3), Ro=0, Rt=(-20, -12), RS=(14, 0, 18), RE=70, LS=(6, 0, -18), LE=66)

# REMADA de cruzeiro: sai do deslize, empurra uma vez e volta para o lado
move("Push", 0.92, [
    k(0, **GLIDE),
    k(0.13, "io", **dict(STILL, LF=(-0.09, 0, -0.74), Lo=1, Lt=(0, -30), H=(-16, -36, -6), P=(0.04, 2.14, -0.12), W=(-12, 18, 2), N=(18, 18, 0), RF=(0.7, 0.75, 0.5), Ro=0, Rt=(4, -40),
                         RS=(-20, -20, 30), RE=60, LS=(40, 10, -34), LE=60)),
    k(0.25, "in2", **dict(STILL, Dk=-3, **REACH)),
    k(0.42, "lin", **dict(STILL, Dk=-4, **SWEEP)),
    k(0.55, "out2", **dict(STILL, **KICK)),
    k(0.7, "io", **dict(STILL, LF=(-0.08, 0, -0.84), Lo=1, Lt=(0, -34), H=(-22, -48, 0), P=(-0.02, 2.44, -0.2), W=(-10, 8, 0), N=(22, 38, 0), RF=(0.5, 1.2, 1.5), Ro=0, Rt=(-20, -58),
                        RS=(50, -30, 40), RE=52, LS=(-16, 20, -50), LE=36)),
    k(0.8, "in2", **dict(GLIDE, P=(-0.04, 2.2, 0))),
    k(0.92, "back", **GLIDE),
], Hit=0.27, Off=0.55)

# ARRANCADA: uma remada atrás da outra, sem voltar para a prancha, mais funda
def deep(pose, y=-0.1, x=-6):
    h, p = pose["H"], pose["P"]
    return dict(STILL, **dict(pose, H=(h[0] + x, h[1], h[2]), P=(p[0], p[1] + y, p[2] - 0.08)))


move("Kick", 0.52, [
    k(0, "in2", **deep(REACH, 0.0)),
    k(0.17, "lin", **deep(SWEEP, 0.02)),
    k(0.28, "out2", **deep(KICK, 0, 0)),
    k(0.41, "io", **deep(PASS)),
    k(0.52, "in2", **deep(REACH, 0.0)),
], Hit=0.03, Off=0.28)

# ---------------------------------------------------------------------------
# PARADO: um pé na prancha, o outro no chão; rola o skate para a frente e para trás, respira e olha a rua
# ---------------------------------------------------------------------------
IDLE = dict(STILL, H=(-4, -26, -5), P=(0.5, 2.02, 0.16), W=(-4, 8, 5), N=(-2, 14, 2), RF=(1.12, 0, 0.42), Ro=0, Rt=(0, -34), LF=(-0.05, 0, -0.5), Lo=1, Lt=(0, -12),
            RS=(-24, 62, 34), RE=96, LS=(26, 10, -12), LE=26)
move("Idle", 5.2, [
    k(0, "sp", **IDLE),
    k(0.9, "sp", Bp=(0, 0, -0.62), H=(-6, -20, -7), P=(0.46, 2.0, -0.02), W=(-6, 4, 6), N=(-4, 40, 2), LS=(44, 10, -14), LE=20, RS=(-20, 62, 36), RE=98),
    k(1.9, "sp", Bp=(0, 0, 0.5), H=(-3, -34, -4), P=(0.54, 2.05, 0.26), W=(-3, 14, 4), N=(0, 44, 4), LS=(8, 10, -16), LE=34, RS=(-28, 62, 34), RE=94),
    k(2.8, "sp", Bp=(0, 0, -0.55), H=(-6, -20, -7), P=(0.46, 2.0, 0.0), W=(-6, 6, 6), N=(-6, -8, 0), LS=(40, 10, -12), LE=22, RS=(-22, 62, 36), RE=98),
    k(3.7, "sp", Bp=(0.05, 0, 0.42), H=(-2, -36, -4), P=(0.56, 2.06, 0.24), W=(-2, 2, 4), N=(-2, -34, -2), LS=(10, 10, -18), LE=36, RS=(-28, 62, 34), RE=94),
    k(4.5, "sp", Bp=(0, 0, 0.1), H=(-5, -28, -5), P=(0.5, 1.99, 0.14), W=(-6, 6, 5), N=(-10, -12, 0), LS=(24, 10, -12), LE=28, RS=(-24, 62, 34), RE=96),
    k(5.2, "sp", **IDLE),
], looped=True)

# ---------------------------------------------------------------------------
# CURVA: a esquerda senta para trás; a direita debruça e quase encosta a mão no chão. O jogo ainda tomba tudo pelo chão
# ---------------------------------------------------------------------------
LEFT = dict(STILL, Dk=6, B=(0, 6, 0), H=(8, -64, 4), P=(-0.3, 1.98, 0.08), W=(-32, 18, 8), N=(22, 40, -4), RF=(0.05, 0, 1.12), LF=(-0.06, 0, -1.04), Ro=1, Lo=1, Rt=(0, -84), Lt=(0, -58),
            RS=(96, -30, 34), RE=26, LS=(-46, 10, -30), LE=18)
RIGHT = dict(STILL, Dk=-6, B=(0, -6, 0), H=(-18, -58, -4), P=(-0.34, 1.94, -0.02), W=(-14, 8, -6), N=(22, 38, 4), RF=(0.05, 0, 1.12), LF=(-0.06, 0, -1.04), Ro=1, Lo=1, Rt=(0, -84),
             Lt=(0, -58), RS=(34, 0, 34), RE=12, LS=(-24, 30, -112), LE=22)
for _name, _pose, _s in (("TurnL", LEFT, 1), ("TurnR", RIGHT, -1)):
    _p, _w = _pose["P"], _pose["W"]
    move(_name, 1.1, [k(0, "sp", **_pose), k(0.55, "sp", P=(_p[0], _p[1] + 0.1, _p[2]), W=(_w[0] + 5, _w[1] + 5 * _s, _w[2]), Dk=4 * _s), k(1.1, "sp", **_pose)], looped=True)

# ---------------------------------------------------------------------------
# PULO: de 0 a 1 é o pulo inteiro, dure o que durar. Bate o rabo, encolhe os joelhos, espera a prancha dar a volta e pega ela com os pés
# ---------------------------------------------------------------------------
AIR0 = dict(B=(26, 0, 0), Bp=(0, 0, 0.1), Bv=1.32, Dk=0, H=(-24, -60, 0), P=(-0.16, 2.2, 0.14), W=(-16, 18, 0), N=(24, 36, 0), RF=(0.05, 0, 1.3), LF=(-0.04, 0.12, -0.9), Ro=1, Lo=1,
            Rt=(-8, -84), Lt=(8, -58), RS=(20, -50, 60), RE=40, LS=(20, 40, -60), LE=40)
TUCK = dict(B=(0, 0, 0), Bp=(0, 0.3, 0), Bv=0, Dk=0, H=(-30, -62, 0), P=(0.02, 3.34, 0.02), W=(-20, 18, 0), N=(34, 38, 0), RF=(0.06, 2.2, 0.8), LF=(-0.06, 2.24, -0.78), Ro=0, Lo=0,
            Rt=(-12, -84), Lt=(-6, -58), RS=(28, -70, 112), RE=34, LS=(28, 70, -112), LE=34)
CATCH = dict(B=(-3, 0, 0), Bp=(0, 0.42, 0), Bv=0, Dk=0, H=(-18, -60, 0), P=(0, 3.1, 0.04), W=(-12, 18, 0), N=(26, 36, 0), RF=(0.05, 0, 1.14), LF=(-0.06, 0, -1.06), Ro=1, Lo=1,
             Rt=(0, -84), Lt=(0, -58), RS=(14, -60, 96), RE=30, LS=(14, 60, -96), LE=30)
move("Air", 1, [
    k(0, **AIR0),
    k(0.14, "out2", B=(30, 0, 0), Bp=(0, 0.5, 0.05), Bv=0.7, H=(-28, -60, 0), P=(-0.12, 2.86, 0.1), RF=(0.05, 0.16, 1.05), LF=(-0.05, 0.1, -0.9), Ro=1, Lo=1, RS=(26, -60, 90), LS=(26, 60, -90)),
    k(0.34, "out", **TUCK),
    k(0.6, "io", **dict(TUCK, P=(0.02, 3.36, 0.02), RS=(28, -70, 120), LS=(28, 70, -120))),
    k(0.8, "io", **CATCH),
    k(1, "io", **dict(CATCH, B=(0, 0, 0), Bp=(0, 0, 0), P=(0, 2.78, 0.02), H=(-14, -60, 0), RS=(10, -50, 74), LS=(10, 50, -74))),
], Hit=0.14)

# MÃO NA PRANCHA: encolhido, a direita segura a borda e a esquerda aponta o céu; a prancha vem junto com os pés
HOLD = dict(B=(10, 6, -10), Bp=(0, 1.5, 0), Bv=0, Dk=0, H=(-46, -70, -8), P=(0.0, 3.42, 0.1), W=(-34, 8, -10), N=(44, 44, 8), RF=(0.02, 0, 0.92), LF=(-0.08, 0, -0.9), Ro=1, Lo=1,
            Rt=(0, -84), Lt=(0, -58), RS=(60, 0, 10), RE=20, LS=(-20, 40, -150), LE=14)
move("Hold", 1, [
    k(0, **AIR0),
    k(0.14, "out2", B=(26, 0, 0), Bp=(0, 0.7, 0.05), Bv=0.6, H=(-34, -62, 0), P=(-0.06, 2.96, 0.08), RF=(0.04, 0, 1.05), LF=(-0.05, 0, -0.9), RS=(40, -20, 40), LS=(10, 50, -110)),
    k(0.32, "out", **HOLD),
    k(0.62, "io", **dict(HOLD, B=(6, 14, -14), LS=(-28, 40, -158), H=(-48, -78, -8))),
    k(0.82, "io", **CATCH),
    k(1, "io", **dict(CATCH, B=(0, 0, 0), Bp=(0, 0, 0), P=(0, 2.78, 0.02), H=(-14, -60, 0), RS=(10, -50, 74), LS=(10, 50, -74))),
], Hit=0.14)

# POUSO: amassa, os braços descem com atraso, sobe passando do ponto
move("Land", 0.5, [
    k(0, **dict(GLIDE, P=(0, 2.78, 0.02), H=(-14, -60, 0), RS=(10, -50, 74), LS=(10, 50, -74))),
    k(0.08, "out2", B=(0, 0, 0), Dk=0, P=(0.02, 1.72, 0.04), H=(-34, -60, 0), W=(-30, 16, 0), N=(38, 36, 0), RS=(6, -40, 92), RE=24, LS=(6, 40, -92), LE=24),
    k(0.17, "io", P=(0.02, 1.74, 0.04), H=(-36, -60, 0), W=(-26, 16, 0), N=(36, 36, 0), RS=(20, -30, 40), RE=40, LS=(20, 30, -40), LE=40),
    k(0.33, "io", P=(-0.04, 2.5, 0.02), H=(-10, -58, 0), W=(-6, 18, 0), N=(8, 36, 0), RS=(10, -60, 70), RE=56, LS=(16, 40, -64), LE=40),
    k(0.5, "io", **GLIDE),
])

# FREADA: o rabo risca o chão, o corpo joga para trás e a prancha escorrega um pouco à frente; no fim o pé desce
SCRAPE = dict(B=(17, 0, 0), Bp=(0, 0, -0.95), Bv=1.32, Dk=0, H=(-6, -66, -20), P=(-0.02, 2.02, -0.1), W=(-16, 26, -12), N=(14, 40, 14), RF=(0.05, 0.02, 1.4), LF=(-0.05, 0, -0.86), Ro=1, Lo=1,
              Rt=(0, -84), Lt=(0, -52), RS=(-10, -30, 40), RE=30, LS=(40, 40, -98), LE=16)
move("Brake", 0.78, [
    k(0, **GLIDE),
    k(0.1, "out2", **dict(SCRAPE, Bp=(0, 0, -0.55), P=(-0.02, 2.04, 0.2))),
    k(0.26, "out", **SCRAPE),
    k(0.36, "io", **dict(SCRAPE, B=(15, 0, 0), Bp=(0, 0, -0.9), P=(0.04, 2.1, -0.3), H=(-8, -58, -12))),
    k(0.5, "in2", B=(0, 0, 0), Bp=(0, 0, -0.5), Bv=1.32, H=(-12, -40, -4), P=(0.34, 2.12, -0.16), W=(-10, 18, 2), N=(12, 24, 4), RF=(0.8, 0.3, 0.7), Ro=0, Rt=(-10, -56), LF=(-0.05, 0, -0.62), Lo=1, Lt=(0, -30),
      RS=(6, 10, 44), RE=60, LS=(34, 20, -50), LE=30),
    k(0.6, "in2", B=(0, 0, 0), Bp=(0, 0, -0.2), H=(-10, -30, -5), P=(0.5, 1.92, 0.06), W=(-10, 10, 5), N=(6, 18, 2), RF=(1.12, 0, 0.42), Ro=0, Rt=(0, -34)),
    k(0.78, "io", **dict(IDLE)),
], Off=0.4)

# SUBIR: joga a prancha no chão com a mão direita, ela quica, e ele pula em cima com os dois pés
move("On", 0.62, [
    k(0, **dict(GLIDE, B=(0, 0, -84), Bp=(1.62, 1.5, 0.1), Bv=0, H=(-6, -10, 0), P=(0.1, 2.06, 0.5), W=(-6, -8, 0), N=(-14, -8, 0), RF=(0.6, 0, 0.6), LF=(-0.44, 0, 0.36), Ro=0, Lo=0, Rt=(0, -10), Lt=(0, 6),
                RS=(24, 0, 12), RE=20, LS=(20, 0, -16), LE=30)),
    k(0.1, "in2", B=(0, 0, -46), Bp=(1.05, 0.9, -0.15), P=(0.06, 1.86, 0.42), H=(-22, -14, 0), W=(-16, -4, 0), N=(4, 0, 0), RS=(48, 0, 6), RE=10, LS=(-30, 0, -26), LE=40),
    k(0.2, "in", B=(-4, 0, 0), Bp=(0, 0, 0), P=(0.04, 2.3, 0.3), H=(-10, -30, 0), RF=(0.4, 0.5, 0.66), LF=(-0.34, 0.6, -0.1), Rt=(-30, -30), Lt=(-20, -10), RS=(20, -20, 60), RE=30, LS=(30, 20, -60), LE=30),
    k(0.27, "out2", B=(5, 0, 0), Bp=(0, 0.16, 0), P=(0.02, 3.0, 0.14), H=(-14, -46, 0), W=(-12, 12, 0), N=(16, 26, 0), RF=(0.16, 1.7, 0.92), LF=(-0.16, 1.7, -0.74), Rt=(-16, -66), Lt=(-10, -44), RS=(20, -50, 104),
      LS=(20, 50, -104)),
    k(0.35, "in2", B=(0, 0, 0), Bp=(0, 0, 0), RF=(0.05, 0.4, 1.1), LF=(-0.06, 0.4, -1.02), Ro=1, Lo=1, Rt=(0, -84), Lt=(0, -58), P=(0, 2.7, 0.04)),
    k(0.42, "in2", RF=(0.05, 0, 1.1), LF=(-0.06, 0, -1.02), P=(0, 1.86, 0.02), H=(-32, -58, 0), W=(-24, 16, 0), N=(34, 36, 0), RS=(10, -40, 60), RE=30, LS=(12, 40, -60), LE=30),
    k(0.62, "back", **GLIDE),
])

# com o malote: a mão direita segura a boca do saco em cima do ombro (só o braço vale)
move("Carry", 0.1, [k(0, **dict(GLIDE, RS=(38, 0, 6), RE=128)), k(0.1, **dict(GLIDE, RS=(38, 0, 6), RE=128))])


# ---------------------------------------------------------------------------
# assar, reduzir e gravar
# ---------------------------------------------------------------------------

def number(v, places):
    text = "%.*f" % (places, v)
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return "0" if text == "-0" else text


def controls():
    """Troca os controles do golpes_rig pelos daqui (só nesta rodada: o arquivo dele não muda)."""
    rig.CHANNELS.clear()
    for name, count in CHANNELS.items():
        rig.CHANNELS[name] = (BONES[name], "rotation_euler" if name in TURN else "location", count)
    rig.CHANNELS["Ro"], rig.CHANNELS["Lo"] = ("pe.R", "scale", 1), ("pe.L", "scale", 1)
    rig.CONTROLS[:] = sorted(set(BONES.values()))
    rig.TURNS.clear()
    rig.TURNS.update(TURN)
    rig.LAG.clear()


def bake(armature, name, step=1 / 120):
    """As curvas do movimento lidas de ponta a ponta: [{ t, angles: { canal: números } }]."""
    _, _, _, curves = rig.make_action(armature, name, MOVES[name])
    length = MOVES[name]["Length"]
    n = max(1, round(length / step))
    return [dict(t=i * length / n, angles=rig.read(curves, i * length / n)) for i in range(n + 1)]


def cook(armature, name):
    data = MOVES[name]
    rows = bake(armature, name)
    if data["Looped"]:  # a emenda: o último instante é o primeiro
        rows[-1] = dict(t=data["Length"], angles=rows[0]["angles"])
    out, count = {}, 0
    for channel, size in CHANNELS.items():
        keys = rig.reduce([dict(t=r["t"], angles={channel: list(r["angles"][channel])}) for r in rows], channel, LOOSE[channel], LOOSE[channel], [data["Hit"]] if data.get("Hit") else [])
        flat = [v for _, v in keys]
        if all(max(abs(a - b) for a, b in zip(v, flat[0])) < 1e-4 for v in flat):
            keys = keys[:1]
        places = 1 if channel in TURN else 3
        out[channel] = "|".join(" ".join([number(t * 1000, 0)] + [number(a, places) for a in v]) for t, v in keys)
        count += len(keys)
    return out, count


HEAD = '''--[[
	SkateMoves (ModuleScript em ReplicatedStorage.Shared): andar de skate, animado no Blender e com os quadros reduzidos.
	NÃO MEXER À MÃO: quem escreve este arquivo é o avenida/art/blender/Manobras.py (rode python3 avenida/art/blender/Manobras.py). Quem lê é o SkateRules.
	[movimento] = { Length (s), Looped, Hit = o pé empurra o chão (s), Off = o pé já saiu (s), <canal> = "milésimos números|milésimos números..." }
	Os canais estão no SkateRules: onde pisa cada pé, para onde vai o quadril e o que a prancha faz (graus e studs, no quadro da prancha parada).
]]

'''


def write(done):
    lines = [HEAD + "return {"]
    for name, data in MOVES.items():
        head = ["Length = %s" % number(data["Length"], 3)] + (["Looped = true"] if data["Looped"] else []) + ["%s = %s" % (f, number(data[f], 3)) for f in ("Hit", "Off") if data.get(f)]
        lines.append("\t%s = { %s," % (name, ", ".join(head)))
        for channel in CHANNELS:
            lines.append('\t\t%s = "%s",' % (channel, done[name][channel]))
        lines.append("\t},")
    lines.append("}")
    with open(TARGET, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def main():
    import bpy
    controls()
    armature = rig.build_scene()
    done, total = {}, 0
    for name in MOVES:
        done[name], count = cook(armature, name)
        total += count
        print("%-6s %.2f s  %3d quadros" % (name, MOVES[name]["Length"], count))
    write(done)
    print("SkateMoves.luau: %d movimentos, %d quadros, %.0f KB" % (len(done), total, os.path.getsize(TARGET) / 1024))
    for arg in sys.argv[1:]:
        if arg.startswith("--blend="):
            bpy.context.scene.frame_end = 320
            bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg[8:]))


if __name__ == "__main__":
    main()
