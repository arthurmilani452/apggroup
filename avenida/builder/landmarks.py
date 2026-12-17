"""
Marcos das zonas (fase 3, Task 13): as medidas dos modelos do Blender (art/blender/Marcos.py) num lugar só, para o
desenho, o gerador (props.py) e os testes baterem.

Cada marco é desenhado na escala 1, no frame da âncora do marco em blocos de hoje (props.clock_tower, ferris_wheel,
windmill, neon_spire, obelisk e gas_pylon na origem com giro 0): chão em y = 0 (o FLOOR do mapa), centro em x = z = 0,
frente para -Z.
  MODELS[nome]["solids"]  as caixas que colidem, as Hitboxes da base: (cx, cy, cz, sx, sy, sz, redondo); redondo = cilindro
                          em pé de diâmetro sx. Só a base (o que se esbarra andando); a roda, as pás e o alto não colidem.
  SPIN[nome]              as peças que se mexem: rótulo -> (ponto, eixo), no frame do modelo na escala 1. O Marcos.py desenha
                          cada uma como peças só dela (<Rótulo>_<RRGGBB>[_<Material>]) e o models.json grava "spin_axes"
                          igual; o gerador grava na âncora Pivot_<Rótulo> (o ponto) e Axis_<Rótulo> (o eixo), e o Swaps
                          junta as peças <Rótulo>_... num Model <Rótulo> dentro do clone, com o pivô no ponto e o UpVector no
                          eixo: a tela gira com Model:PivotTo(pivô * CFrame.Angles(0, a, 0)) (a mão direita em volta do
                          eixo) ou desliza com pivô * CFrame.new(0, d, 0), sem recalcular nada.
  RPM[nome]               (rótulo, rpm) do atributo Spin = "<rótulo>:<rpm>" da âncora (a Vida no mapa gira a peça).
  CLOCK                   os marcos com o atributo Clock = true (a Vida no mapa anda os ponteiros com a hora do DayCycle).
  ALPHAS[nome]            Alpha_<Rótulo> da âncora (a água do chafariz: o vidro do Roblox só deixa ver através com
                          Transparency acima de 0).

Relógio: um mostrador em cada face da torre (CLOCK_FACES). Os ponteiros de cada face são peças que se mexem: Ponteiro
(horas) e PonteiroMin (minutos) na frente (-Z), Ponteiro2/PonteiroMin2 na esquerda (-X), Ponteiro3/PonteiroMin3 atrás
(+Z) e Ponteiro4/PonteiroMin4 na direita (+X): todo rótulo que começa com PonteiroMin é dos minutos, os outros Ponteiro... das
horas. Todos desenhados apontando para as 12; o eixo entra na torre, então o ângulo positivo anda no sentido horário para
quem olha o mostrador (ângulo = fração da volta x 2 pi).
"""

# ------------------------------------------------------------------ medidas que o desenho e as Hitboxes dividem

# torre do relógio: pedestal de 9 x 2 x 9 e corpo de tijolo de 7 x 22 x 7 (o de blocos); o mostrador no meio da casa do
# relógio, a CLOCK_D do centro (a face da casa), os ponteiros na frente dele
CLOCK_Y = 27.8
CLOCK_D = 3.6  # meia largura da casa do relógio (a face dos mostradores)
HAND_D = {"Ponteiro": 3.9, "PonteiroMin": 4.02}  # onde fica cada ponteiro (distância do centro da torre)
CLOCK_FACES = (("", (0.0, -1.0)), ("2", (-1.0, 0.0)), ("3", (0.0, 1.0)), ("4", (1.0, 0.0)))  # sufixo, normal (x, z)

# roda-gigante: o eixo a 22 do chão (r + 5 dos blocos), o aro de 17 e as cápsulas por fora dele; a plataforma de 25,5 x 1,2
# x 9 (a base em blocos); os 4 pés (cavaletes) saem de sapatas em cima da plataforma
WHEEL = dict(hub=22.0, r=17.0, pod_r=19.0, pod=1.55, pods=12, deck=(25.5, 1.2, 9.0), foot=(10.2, 3.0), foot_size=(2.0, 1.6, 2.0),
             leg_top_z=1.5, leg=0.45)

# moinho (cata-vento de fazenda): torre de 4 pernas das sapatas (FOOT) até o topo (TOP, TOP_HALF), roda de pás de frente
# para -Z no alto
MILL = dict(foot=3.0, pad=(1.3, 0.6), top=20.0, top_half=0.7, leg=0.22, rotor=(0.0, 22.4, -2.0), rotor_r=4.4)

# torre neon: pódio de 14 x 4 x 14, haste que abre em baixo (flare: raio no pódio e altura onde acaba) e afina até o
# disco do mirante
SPIRE = dict(h=92.0, podium=(14.0, 4.0), flare=(4.4, 11.0), shaft_r=2.85, shaft_top=80.0)

# totem do posto: base, dois postes a +-3,5 e a placa de 13 x 6,4 com o texto GASOLINA (o da placa em blocos) a y = 25,4
TOTEM = dict(base=(9.6, 1.0, 2.0), post_x=3.5, post_d=1.4, post_top=22.2)


def _leg_box(foot_x, foot_z, foot_half, y_foot, top_x, top_y, r, y0, y1):
    """Caixa (cx, cy, cz, sx, sy, sz, False) em volta do pé de uma perna inclinada de (foot_x, y_foot, foot_z) até
    (top_x, top_y, ...) com raio r, de y0 a y1 (a sapata de meia largura foot_half embaixo)."""
    x_at = foot_x + (top_x - foot_x) * (y1 - y_foot) / (top_y - y_foot)
    lo, hi = min(x_at - r, foot_x - foot_half), foot_x + foot_half
    return ((lo + hi) / 2, (y0 + y1) / 2, foot_z, hi - lo, y1 - y0, 2 * foot_half, False)


def _wheel_solids():
    w = WHEEL
    dw, dh, dd = w["deck"]
    fx, fz = w["foot"]
    fs = w["foot_size"]
    out = [(0.0, dh / 2, 0.0, dw, dh, dd, False)]
    for kx in (-1, 1):
        for kz in (-1, 1):
            cx, cy, cz, sx, sy, sz, _ = _leg_box(fx, fz, fs[0] / 2, dh + fs[1], 0.0, w["hub"], w["leg"], dh, 6.0)
            out.append((kx * cx, cy, kz * cz, sx, sy, sz, False))
    return out


def _mill_solids():
    m = MILL
    out = []
    for kx in (-1, 1):
        for kz in (-1, 1):
            cx, cy, cz, sx, sy, sz, _ = _leg_box(m["foot"], m["foot"], m["pad"][0] / 2, m["pad"][1], m["top_half"], m["top"],
                                                 m["leg"], 0.0, 6.0)
            out.append((kx * cx, cy, kz * cx, sx, sy, sx, False))  # a perna desce na diagonal: a caixa é quadrada
    out.append((0.0, 3.0, 0.0, 1.0, 6.0, 1.0, True))  # a bomba d'água no meio da torre e a vara dela
    return out


MODELS = {
    "TorreRelogio": dict(block="clock_tower", solids=[(0.0, 1.0, 0.0, 9.0, 2.0, 9.0, False), (0.0, 13.0, 0.0, 7.0, 22.0, 7.0, False)]),
    "RodaGigante": dict(block="ferris_wheel", solids=_wheel_solids()),
    "Moinho": dict(block="windmill", solids=_mill_solids()),
    "TorreNeon": dict(block="neon_spire", solids=[
        (0.0, SPIRE["podium"][1] / 2, 0.0, SPIRE["podium"][0], SPIRE["podium"][1], SPIRE["podium"][0], False),
        (0.0, (SPIRE["podium"][1] + SPIRE["flare"][1]) / 2, 0.0, 2 * SPIRE["flare"][0], SPIRE["flare"][1] - SPIRE["podium"][1],
         2 * SPIRE["flare"][0], True),
        (0.0, (SPIRE["flare"][1] + SPIRE["shaft_top"]) / 2, 0.0, 2 * SPIRE["shaft_r"], SPIRE["shaft_top"] - SPIRE["flare"][1],
         2 * SPIRE["shaft_r"], True)]),
    "Obelisco": dict(block="obelisk", solids=[(0.0, 0.7, 0.0, 20.0, 1.4, 20.0, True), (0.0, 3.0, 0.0, 7.0, 6.0, 7.0, False),
                                              (0.0, 11.5, 0.0, 4.4, 10.0, 4.4, False)]),
    "TotemPosto": dict(block="gas_pylon", solids=[
        (0.0, TOTEM["base"][1] / 2, 0.0, *TOTEM["base"], False),
        *[(k * TOTEM["post_x"], (TOTEM["base"][1] + TOTEM["post_top"]) / 2, 0.0, TOTEM["post_d"],
           TOTEM["post_top"] - TOTEM["base"][1], TOTEM["post_d"], True) for k in (-1, 1)]]),
}


def _clock_hands():
    out = {}
    for suffix, (nx, nz) in CLOCK_FACES:
        for label, d in HAND_D.items():
            out[label + suffix] = ((nx * d, CLOCK_Y, nz * d), (0.0 - nx, 0.0, 0.0 - nz))  # o eixo entra na torre
    return out


SPIN = {
    "TorreRelogio": _clock_hands(),
    "RodaGigante": {"Roda": ((0.0, WHEEL["hub"], 0.0), (0.0, 0.0, 1.0))},
    "Moinho": {"Pas": (MILL["rotor"], (0.0, 0.0, 1.0))},
}
RPM = {"RodaGigante": ("Roda", 0.5), "Moinho": ("Pas", 3.0)}
CLOCK = ("TorreRelogio",)
ALPHAS = {"Obelisco": {"Agua": 0.3, "Jato": 0.35}}


def solid_boxes(name):
    """As caixas que colidem do marco, na escala 1: (cx, cy, cz, sx, sy, sz, redondo)."""
    return list(MODELS[name]["solids"])


def spin_attribute(name):
    """O valor do atributo Spin da âncora ("<rótulo>:<rpm>") ou None."""
    if name not in RPM:
        return None
    label, rpm = RPM[name]
    return f"{label}:{rpm:g}"
