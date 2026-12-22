"""
Deserto com detalhes e o disco de nascer da praça (parte E, Task 4). Os quatro modelos saem de art/blender/DesertoPraca.py:
  Ossada       a ossada de um bicho deitada na areia (enfeite de chão: nada colide)
  PlacaVelha   a placa de estrada velha, de seta, com uma tábua quebrada (só o poste colide, numa Hitbox redonda pequena)
  PosteTorto   o poste de luz inclinado, de fio solto (só o pé do mastro colide, numa Hitbox redonda pequena)
  DiscoNascer  o disco do ponto de nascer da praça, com a estrela do jogo em relevo (não colide)
O sapê em camadas do Quiosque (a FachadaQuiosque, de art/blender/Fachadas.py) é o mesmo modelo de antes, enviado de novo no mesmo
id: o gerador não muda.

Cada peça é uma âncora de troca (swap.anchor) com a versão em blocos por baixo (a ossada, a placa e o poste em blocos; o disco
de mármore com uma estrela de oito pontas), então sem o modelo nada some. Nada aqui sorteia do RNG do mapa: o lugar, o giro, o
tamanho e a cor de cada peça saem de uma conta fixa do lugar (mix, o mesmo embaralhado de inteiros do enfeites.py), e os blocos
levam cor exata (exact), que também não sorteia. O resto do mapa sai igual, com ou sem esta parte.

Cada peça do Deserto fica longe de tudo que a zona e o mapa já têm (as reservas do Placer, o registro de peças da common.BOXES, as
âncoras, as lojas, a avenida e as pistas dos pedestres, pelo lawn.static_blocked e pelo lawn._Index).
"""
import math

import lawn
from common import MAP, box
from decor import B, C, D, FLOOR, frame
from enfeites import between, mix
from rbxlx import Inst, Int
from swap import anchor, hitbox

X0, ZL = MAP["AvenueStartX"], MAP["ZoneLength"]
SPAWN_AT = (0.0, 28.0)  # o ponto de nascer (o mesmo lugar e o tamanho da placa quadrada de antes: 10 x 10)
SPAWN_Y, SPAWN_SIZE, SPAWN_H = 0.21, 10.0, 0.3  # o centro e a espessura da placa de antes
# o pé do disco. O disco não colide: quem nasce fica no piso da praça (o topo do PlazaInner, 0,25). O mármore (0,24 de altura) sai 0,05
# acima do piso (sem cintilar com ele) e a estrela, em relevo baixo, mais 0,08: os pés afundam no máximo 0,13 (eram 0,31, com o pé em 0,12)
DISC_Y0 = 0.06
STAR_RISE = ((0.02, 0.06), (0.05, 0.06))  # (o meio acima do mármore, a espessura) das duas estrelas em blocos, como no modelo
SPAWN_COLOR = (236, 222, 196)  # a cor da placa de antes (o Spawn invisível a guarda)
DISC_COLOR, STAR_COLOR = (224, 206, 172), (255, 188, 46)

# o que cada modelo tem: o pé (raio, em studs, na escala 1), a faixa de escala, quantas peças entram em cada metade do Deserto (lado),
# quantas peças em blocos (a Anchor, a Hitbox e os blocos) cada uma gasta e o que colide
DESERT = {
    "Ossada": dict(foot=3.6, scale=(0.9, 1.4), per_side=3, parts=5, label="DesertBones"),
    "PlacaVelha": dict(foot=1.75, scale=(0.95, 1.2), per_side=3, parts=5, label="DesertSign"),
    "PosteTorto": dict(foot=3.5, scale=(0.95, 1.15), per_side=3, parts=4, label="DesertPole"),
}
SALT = {"Ossada": 40, "PlacaVelha": 60, "PosteTorto": 80}  # o embaralhado de cada família (a conta fixa do lugar)
APART = 4.0  # folga entre duas peças novas
POLE_APART = 30.0  # e entre dois postes de luz (uma fileira, não um bando)
CLEAR = 0.6  # folga até uma peça que o mapa já tem
X_EDGE = 9.0  # das pontas da zona (a vista da zona 1 não alcança a zona 3; o gramado da zona 4 não conhece estas peças)
Z_MAX = 225.0

BONE_TONES = [(240, 232, 208), (232, 222, 192), (246, 238, 218)]
BOARD_TONES = [(176, 132, 88), (160, 120, 82), (190, 146, 98), (150, 118, 90)]
STRIPE_TONES = [(178, 98, 80), (96, 120, 168), (200, 160, 70)]
POLE_TONES = [(96, 72, 52), (110, 84, 60), (86, 66, 50)]


def _slots(x0, kind):
    """Os lugares de tentativa da família `kind` na zona que começa em x0: [(ordem, x, z, lado)], os de cada lado numa grade com o
    embaralhado do lugar. O poste: uma fileira de cada lado da avenida (de 42 a 90 de |z|, a cada 48 em x); a placa: 4 faixas perto
    da avenida (de 34 a 100); a ossada: o campo todo (de 50 a 200)."""
    out = []
    for side in (-1, 1):
        for i in range(7):
            for j in range(4):
                if kind == "PosteTorto":
                    if j > 2 or i > 3:
                        continue
                    x = x0 + 26.0 + 48.0 * i + between(i * 7 + j, side, SALT[kind], -6.0, 6.0)
                    z = side * (42.0 + 22.0 * j + between(i * 7 + j, side, SALT[kind] + 1, 0.0, 7.0))
                elif kind == "PlacaVelha":
                    x = x0 + 16.0 + 26.0 * i + between(i * 7 + j, side, SALT[kind], -7.0, 7.0)
                    z = side * (34.0 + 22.0 * j + between(j, i * 3 + side, SALT[kind] + 1, -4.0, 4.0))
                else:
                    x = x0 + 14.0 + 28.0 * i + between(i * 7 + j, side, SALT[kind], -9.0, 9.0)
                    z = side * (50.0 + 48.0 * j + between(j, i * 3 + side, SALT[kind] + 1, -14.0, 14.0))
                out.append((mix(i * 11 + j, side, SALT[kind] + 2), x, z, side))
    return sorted(out)


def _bones(parent, x, z, ry, s, colors):
    m = Inst("Model", DESERT["Ossada"]["label"])
    f = frame(x, z, ry)
    bone = colors["Osso"]
    sx, sz = f(-1.75 * s, 0.0)
    B(m, "Skull", sx, FLOOR + 0.6 * s, sz, 1.25 * s, bone, "Sandstone", exact=True, shadow=False)
    px, pz = f(0.7 * s, 0.0)
    D(m, "Spine", px, FLOOR + 0.62 * s, pz, 3.2 * s, 0.34 * s, 0.34 * s, bone, "Sandstone", ry=ry, exact=True, shadow=False)
    qx, qz = f(1.0 * s, 1.55 * s)
    D(m, "Bone", qx, FLOOR + 0.15 * s, qz, 1.7 * s, 0.2 * s, 0.2 * s, bone, "Sandstone", ry=ry, exact=True, shadow=False)
    return m


def _sign(parent, x, z, ry, s, colors):
    m = Inst("Model", DESERT["PlacaVelha"]["label"])
    f = frame(x, z, ry)
    C(m, "Post", x, FLOOR + 1.75 * s, z, 3.5 * s, 0.5 * s, (96, 72, 52), "Wood", exact=True, shadow=False)
    bx, bz = f(0.1 * s, -0.26 * s)
    D(m, "Board", bx, FLOOR + 2.85 * s, bz, 2.9 * s, 0.9 * s, 0.16 * s, colors["Tabua"], "Wood", ry=ry, exact=True, shadow=False)
    kx, kz = f(0.62 * s, -0.26 * s)
    D(m, "BrokenBoard", kx, FLOOR + 1.95 * s, kz, 1.5 * s, 0.6 * s, 0.14 * s, colors["Tabua"], "Wood", ry=ry, exact=True, shadow=False)
    hitbox(m, x, FLOOR + 1.75 * s, z, 0.5 * s, 3.5 * s, 0.5 * s, round_=True)
    return m


def _pole(parent, x, z, ry, s, colors):
    m = Inst("Model", DESERT["PosteTorto"]["label"])
    f = frame(x, z, ry)
    C(m, "Pole", x, FLOOR + 3.4 * s, z, 6.8 * s, 0.6 * s, colors["Mastro"], "Wood", exact=True, shadow=False)
    ax, az = f(0.7 * s, 0.0)
    D(m, "Crossarm", ax, FLOOR + 6.2 * s, az, 3.2 * s, 0.3 * s, 0.3 * s, (132, 98, 68), "Wood", ry=ry, exact=True, shadow=False)
    hitbox(m, x, FLOOR + 1.6 * s, z, 0.7 * s, 3.2 * s, 0.7 * s, round_=True)
    return m


def place(parent, kind, x, z, ry, s, colors):
    """Põe a peça `kind` em (x, z) girada ry graus e na escala s: o Model com a versão em blocos, a âncora e, na placa e no poste, a
    Hitbox redonda do poste (a única peça que colide)."""
    maker = dict(Ossada=_bones, PlacaVelha=_sign, PosteTorto=_pole)[kind]
    m = maker(parent, x, z, ry, s, colors)
    anchor(m, kind, x, FLOOR, z, ry=ry, scale=s, colors=colors)
    parent.add(m)
    return m


def _look(kind, x, z, side):
    """O giro, a escala e as cores de uma peça, tudo da conta fixa do lugar."""
    salt = SALT[kind]
    lo, hi = DESERT[kind]["scale"]
    s = round(between(x, z, salt + 3, lo, hi), 2)
    if kind == "Ossada":
        return between(x, z, salt + 4, 0.0, 360.0), s, {"Osso": BONE_TONES[mix(x, z, salt + 5) % len(BONE_TONES)]}
    if kind == "PlacaVelha":  # de frente para a avenida (a frente é -Z no modelo), um pouco torta
        return (0.0 if side > 0 else 180.0) + between(x, z, salt + 4, -28.0, 28.0), s, {
            "Tabua": BOARD_TONES[mix(x, z, salt + 5) % len(BOARD_TONES)], "Faixa": STRIPE_TONES[mix(x, z, salt + 6) % len(STRIPE_TONES)]}
    base = 0.0 if mix(x, z, salt + 4) % 2 else 180.0  # o poste pende para um lado ou para o outro da avenida
    return base + between(x, z, salt + 5, -18.0, 18.0), s, {"Mastro": POLE_TONES[mix(x, z, salt + 6) % len(POLE_TONES)]}


def scatter(parent, pl, x0):
    """Espalha as peças do Deserto da zona que começa em x0: cada família tenta os lugares dela (_slots) na ordem do embaralhado e
    fica com os `per_side` primeiros de cada lado onde cabe: fora do que o mapa já tem (pl, o registro de peças e as âncoras), das
    lojas, da avenida, das pistas e de uma peça nova. Devolve [(modelo, x, z, giro, escala)]."""
    index = lawn._Index()
    placed = []
    for kind, spec in DESERT.items():
        left = {-1: spec["per_side"], 1: spec["per_side"]}
        for _, x, z, side in _slots(x0, kind):
            if not left[side] or not x0 + X_EDGE <= x <= x0 + ZL - X_EDGE or abs(z) > Z_MAX:
                continue
            ry, s, colors = _look(kind, x, z, side)
            r = spec["foot"] * s
            if lawn.static_blocked(x, z, r) or not pl.free(x, z, 2 * r, 2 * r, 1.0) or index.hit(x, z, r + CLEAR):
                continue
            if any(math.hypot(x - px, z - pz) < max(r + pr + APART, POLE_APART if k == kind == "PosteTorto" else 0.0)
                   for k, px, pz, _, ps, pr in placed):
                continue
            place(parent, kind, x, z, ry, s, colors)
            pl.reserve(x, z, 2 * r, 2 * r)
            placed.append((kind, x, z, ry, s, r))
            left[side] -= 1
    return [(k, x, z, ry, s) for k, x, z, ry, s, _ in placed]


# ---------------------------------------------------------------------------------------------------- disco de nascer

def spawn_disc(parent):
    """O ponto de nascer da praça: o piso de nascer (SpawnLocation Spawn, o lugar e o tamanho de sempre) fica só como o ponto (invisível,
    não colide) e o que se vê é a âncora DiscoNascer (disco de mármore com a estrela do jogo em relevo) no mesmo lugar, com a versão
    em blocos por baixo (o disco liso e a estrela de oito pontas): nada colide nela."""
    x, z = SPAWN_AT
    parent.add(box("Spawn", x, SPAWN_Y, z, SPAWN_SIZE, SPAWN_H, SPAWN_SIZE, SPAWN_COLOR, "Marble", cls="SpawnLocation", Neutral=True,
                   Duration=Int(0), collide=False, transparency=1, CanQuery=False, CastShadow=False))
    m = Inst("Model", "SpawnDisc")
    top = DISC_Y0 + 0.24
    C(m, "Disc", x, DISC_Y0 + 0.12, z, 0.24, SPAWN_SIZE, DISC_COLOR, "Marble", exact=True, shadow=False)
    for k, (size, (rise, thick)) in enumerate(zip((3.4, 2.4), STAR_RISE)):  # a de cima um pouco mais alta e menor, girada
        D(m, "Star", x, top + rise, z, size, thick, size, STAR_COLOR, "Metal", ry=45.0 * k, exact=True, shadow=False)
    anchor(m, "DiscoNascer", x, DISC_Y0, z)
    parent.add(m)
    return m
