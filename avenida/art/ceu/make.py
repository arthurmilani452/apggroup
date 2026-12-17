#!/usr/bin/env python3
"""
O céu de desenho (Task 29): as 6 faces do Sky do Roblox em 1024 x 1024, em três horas do dia (dia, tarde e noite), desenhadas por
script (sem custo, sem IA). Um degradê macio, nuvens fofas brancas com sombra lilás e nada mais: sem sol desenhado (o sol e a lua do
Roblox continuam) e sem entulho no alto.

    python3 avenida/art/ceu/make.py            # grava ceu_<face>.png, ceu_tarde_<face>.png e ceu_noite_<face>.png aqui

Por que três: o Sky do Roblox não escurece sozinho à noite (a imagem é sempre a mesma). O ZoneLight troca as 6 imagens pela hora do
DayCycle (DayCycle.SkyPhase): o dia é o azul, a tarde (uma hora em volta do nascer e do pôr do sol, e a Cidade Neon, de hora fixa
18,5) é quente e lilás, e a noite é azul-marinho com nuvens apagadas.

O céu é uma função da direção (a cor de cada pixel é o céu na direção dele), então as 6 faces se encaixam nas quinas sem emenda.
O mapeamento das faces (a convenção do Roblox, vista de dentro do cubo, o Y para cima):
    ft olha para -Z (a direita é +X)    bk olha para +Z (a direita é -X)
    rt olha para +X (a direita é +Z)    lf olha para -X (a direita é -Z)
    up olha para +Y (o alto da imagem é -Z)    dn olha para -Y (o alto da imagem é -Z)
A prévia (tools/preview/main.js) usa as mesmas contas. As nuvens ficam longe do zênite (somem acima de 55 a 68 graus) para a
orientação da face de cima não importar (ela fica lisa, um degradê redondo).
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = 1024
FACES = ["ft", "bk", "lf", "rt", "up", "dn"]
PHASES = ["dia", "tarde", "noite"]

# direção (x, y, z) de cada face em função de u (direita, -1 a 1) e v (cima, -1 a 1) da imagem
DIRS = {
    "ft": lambda u, v: (u, v, -np.ones_like(u)),
    "bk": lambda u, v: (-u, v, np.ones_like(u)),
    "rt": lambda u, v: (np.ones_like(u), v, u),
    "lf": lambda u, v: (-np.ones_like(u), v, -u),
    "up": lambda u, v: (-u, np.ones_like(u), -v),
    "dn": lambda u, v: (u, -np.ones_like(u), -v),
}


def name(phase, face):
    """O nome da imagem (e do AssetIds): ceu_<face> no dia, ceu_<fase>_<face> na tarde e na noite."""
    return f"ceu_{face}" if phase == "dia" else f"ceu_{phase}_{face}"


def face_dir(face, u, v):
    """Direção (unitária, N x 3) do ponto (u, v) da face (u e v de -1 a 1; u para a direita, v para cima)."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    d = np.stack(DIRS[face](u, v), axis=-1)
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def pixel_of(d, face=None):
    """(face, px, py) do pixel que a direção d acerta (a conta inversa do face_dir). Com face, a projeção naquela face (para olhar
    os dois lados de uma quina); sem ela, a face de que d mais se aproxima."""
    x, y, z = (float(c) for c in d)
    if face is None:
        ax = max(abs(x), abs(y), abs(z))
        if ax == abs(z):
            face = "ft" if z < 0 else "bk"
        elif ax == abs(x):
            face = "rt" if x > 0 else "lf"
        else:
            face = "up" if y > 0 else "dn"
    u, v = {
        "ft": lambda: (x / -z, y / -z),
        "bk": lambda: (-x / z, y / z),
        "rt": lambda: (z / x, y / x),
        "lf": lambda: (-z / -x, y / -x),
        "up": lambda: (-x / y, -z / y),
        "dn": lambda: (x / -y, -z / -y),
    }[face]()
    px = int(np.clip(np.floor((u + 1) * SIZE / 2), 0, SIZE - 1))
    py = int(np.clip(np.floor((1 - v) * SIZE / 2), 0, SIZE - 1))
    return face, px, py


# ---------------------------------------------------------------- as cores

def _rgb(*c):
    return np.array(c, float)


# cada hora: o degradê (elevação em graus -> cor) e as cores da nuvem (a parte clara, a sombra e a mistura com o horizonte)
LOOKS = {
    "dia": dict(
        stops=[(-90, _rgb(176, 218, 250)), (0, _rgb(186, 224, 252)), (14, _rgb(132, 196, 250)), (45, _rgb(88, 160, 240)), (90, _rgb(60, 128, 226))],
        cloud=_rgb(255, 255, 255), shade=_rgb(206, 196, 242), haze=0.45,
    ),
    "tarde": dict(
        stops=[(-90, _rgb(255, 205, 168)), (0, _rgb(255, 212, 170)), (9, _rgb(252, 172, 168)), (28, _rgb(196, 150, 218)), (60, _rgb(116, 118, 214)),
               (90, _rgb(84, 98, 200))],
        cloud=_rgb(255, 236, 228), shade=_rgb(212, 150, 202), haze=0.5,
    ),
    "noite": dict(
        stops=[(-90, _rgb(74, 72, 140)), (0, _rgb(80, 78, 148)), (14, _rgb(50, 54, 122)), (45, _rgb(30, 36, 96)), (90, _rgb(16, 20, 62))],
        cloud=_rgb(146, 148, 208), shade=_rgb(84, 84, 150), haze=0.55,
    ),
}

# as nuvens: (azimute em graus a partir de -Z para +X, elevação do chão da nuvem, largura em graus, semente da forma)
# Dez nuvens grandes ao redor (uma ou duas por vista), umas pequenas mais altas e umas bem pequenas perto do horizonte: calmo, sem entulho.
CLOUDS = [
    (8, 15, 26, 1), (46, 24, 15, 2), (78, 11, 22, 3), (118, 28, 13, 4), (150, 14, 25, 5), (190, 22, 17, 6), (226, 12, 24, 7),
    (262, 30, 14, 8), (298, 16, 27, 9), (336, 26, 16, 10),
    (30, 6, 9, 11), (100, 5, 8, 12), (170, 6, 9, 13), (244, 5, 8, 14), (318, 6, 9, 15),
]
EDGE = 0.0045  # a maciez da borda (rad): borda de desenho, sem serrilhado
SHADE_EDGE = 0.008


def _smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def gradient(phase, d):
    """O degradê do céu na direção d (N x 3), 0 a 255."""
    el = np.degrees(np.arcsin(np.clip(d[:, 1], -1, 1)))
    stops = LOOKS[phase]["stops"]
    xs = [s[0] for s in stops]
    col = np.stack([np.interp(el, xs, [s[1][k] for s in stops]) for k in range(3)], axis=-1)
    return col


def _cloud_shape(seed):
    """As bolas de uma nuvem na largura 1: um corpo de chão chato (uma cápsula) com 3 a 4 bolinhas por cima, a forma que muda por semente.
    (cx, cy, raio); a cápsula vai de x = -0,5 + ... a 0,5 - ... na altura 0 com o raio dado."""
    rng = np.random.default_rng(seed)
    flip = rng.random() < 0.5
    body = 0.15 + 0.02 * rng.random()
    puffs = [(-0.30, 0.13, 0.15), (-0.06, 0.25, 0.22), (0.19, 0.19, 0.18), (0.37, 0.08, 0.12)]
    out = []
    for cx, cy, r in puffs:
        cx = (-cx if flip else cx) + rng.uniform(-0.03, 0.03)
        out.append((cx, cy + rng.uniform(-0.03, 0.03), r * rng.uniform(0.9, 1.12)))
    return body, out


def _sdf(x, y, body, puffs):
    """A distância com sinal (negativa dentro) da nuvem na largura 1: a união da cápsula do chão e das bolas."""
    seg = 0.34  # meia-largura da cápsula (centro das pontas)
    px = np.clip(x, -seg, seg)
    d = np.hypot(x - px, y) - body
    for cx, cy, r in puffs:
        d = np.minimum(d, np.hypot(x - cx, y - cy) - r)
    return d


def _clouds(phase, d, col):
    """Põe as nuvens da hora por cima do degradê (col, N x 3, muda no lugar)."""
    look = LOOKS[phase]
    el = np.arcsin(np.clip(d[:, 1], -1, 1))
    fade = 1 - _smooth(np.radians(55), np.radians(68), el)  # sem nuvem perto do zênite
    below = _smooth(np.radians(-2), np.radians(1), el)  # nem embaixo do horizonte
    for az_d, el_d, width_d, seed in CLOUDS:
        az_c, w = np.radians(az_d), np.radians(width_d)
        body, puffs = _cloud_shape(seed)
        el_c = np.radians(el_d) + body * w  # o centro da cápsula: o chão da nuvem fica em el_d
        c = np.array([np.cos(el_c) * np.sin(az_c), np.sin(el_c), -np.cos(el_c) * np.cos(az_c)])
        reach = (0.5 + 0.6) * w  # tudo o que a nuvem alcança, em rad (largura e uma folga)
        near = np.nonzero(d @ c > np.cos(min(reach * 1.4, 1.2)))[0]
        if not len(near):
            continue
        dn = d[near]
        e = np.arcsin(np.clip(dn[:, 1], -1, 1))
        a = np.arctan2(dn[:, 0], -dn[:, 2])
        x = ((a - az_c + np.pi) % (2 * np.pi) - np.pi) * np.cos(el_c) / w
        y = (e - el_c) / w
        s = _sdf(x, y, body, puffs)
        cover = 1 - _smooth(-EDGE / w, EDGE / w, s)
        # a sombra: o que está dentro da nuvem e fora da mesma nuvem deslocada para cima e para o lado da luz (de cima e à esquerda)
        lit = _sdf(x + 0.07, y - 0.17, body, puffs)
        shade = _smooth(-SHADE_EDGE / w, SHADE_EDGE / w, lit)
        color = look["cloud"][None, :] * (1 - shade[:, None]) + look["shade"][None, :] * shade[:, None]
        # perto do horizonte a nuvem esmaece para o céu (distância)
        haze = look["haze"] * (1 - _smooth(0, np.radians(9), e))
        color = color * (1 - haze[:, None]) + col[near] * haze[:, None]
        alpha = (cover * fade[near] * below[near])[:, None]
        col[near] = col[near] * (1 - alpha) + color * alpha
    return col


def sky_color(phase, d, clouds=True):
    """A cor do céu da hora (dia, tarde ou noite) nas direções d (N x 3, unitárias), 0 a 255 (float)."""
    d = np.asarray(d, float)
    col = gradient(phase, d)
    if clouds:
        col = _clouds(phase, d, col)
    return col


def render(phase, clouds=True):
    """{face: imagem RGB 1024 x 1024} da hora."""
    c = (np.arange(SIZE) + 0.5) / (SIZE / 2) - 1  # o centro de cada pixel, de -1 a 1
    u, v = np.meshgrid(c, -c)  # a linha 0 é o alto
    out = {}
    for face in FACES:
        d = face_dir(face, u.ravel(), v.ravel())
        rgb = np.clip(np.rint(sky_color(phase, d, clouds)), 0, 255).astype(np.uint8)
        out[face] = Image.fromarray(rgb.reshape(SIZE, SIZE, 3), "RGB")
    return out


def main():
    for phase in PHASES:
        for face, im in render(phase).items():
            path = os.path.join(HERE, name(phase, face) + ".png")
            im.save(path, optimize=True)
            print(path)


if __name__ == "__main__":
    main()
