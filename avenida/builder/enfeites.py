"""
Enfeites de bloco que viram modelo (parte E, Task 3): a caixa de correio, a trave do campinho, o balanço de pneu, a toalha de
praia, a bola de mato, o telão de neon e a poça de lava. Os sete modelos saem de art/blender/Enfeites.py; cada enfeite de hoje
continua com a versão em blocos dele (o que o decor.py, props.py e world.py já desenhavam), agora dentro de um Model que é a
âncora de troca (swap.anchor) no mesmo lugar: sem o modelo nada some e a colisão é a mesma de antes (só as 4 Hitboxes dos postes
das traves colidem; o resto nunca colidiu).

A variedade (cor da caixa e da bandeirinha, giro e tamanho de cada enfeite) NÃO sai do RNG do mapa: sai de uma conta fixa do lugar
(mix e unit abaixo, um embaralhado de inteiros de x, z e de um número de cada uso). Assim o mapa de antes continua igual (nenhum
sorteio a mais) e dois enfeites vizinhos não saem cópia um do outro. A versão em blocos (o que aparece sem o modelo) não muda.
"""
import math

from swap import anchor, hitbox

MASK = 0xFFFFFFFF


def mix(x, z, salt):
    """Um inteiro de 32 bits que só depende do lugar (x, z, ao 1/16 de stud) e de `salt`: o embaralhado fixo da variedade."""
    h = (int(round(x * 16)) * 0x9E3779B1 ^ int(round(z * 16)) * 0x85EBCA77 ^ (salt + 1) * 0xC2B2AE3D) & MASK
    h ^= h >> 16
    h = h * 0x85EBCA6B & MASK
    h ^= h >> 13
    h = h * 0xC2B2AE35 & MASK
    return h ^ (h >> 16)


def unit(x, z, salt):
    """Um número em [0, 1) fixo do lugar e do uso (salt)."""
    return mix(x, z, salt) / 4294967296.0


def between(x, z, salt, lo, hi):
    return lo + (hi - lo) * unit(x, z, salt)


# ---------------------------------------------------------------------------------------------------- caixa de correio

MAILBOX_RED = (200, 60, 50)  # a cor de hoje (a das casinhas); a de cada terreno de base é a da base e não muda
MAILBOX_COLORS = [(200, 60, 50), (60, 120, 205), (245, 200, 60), (72, 160, 96), (238, 238, 232), (232, 128, 50)]
FLAG_COLORS = [(255, 200, 61), (255, 90, 80), (60, 200, 255), (250, 250, 250)]


def mailbox(model, x, y0, z, ry, color):
    """Âncora da CaixaCorreio (frente para +Z, como a versão em blocos). A caixa das casinhas (o vermelho de hoje) sai em seis
    cores; a de cada terreno de base fica na cor da base. A bandeirinha, o tamanho (0,92 a 1,12) e o giro (até 6 graus) variam."""
    paint = tuple(color)
    if paint == MAILBOX_RED:
        paint = MAILBOX_COLORS[mix(x, z, 1) % len(MAILBOX_COLORS)]
    flag = FLAG_COLORS[mix(x, z, 2) % len(FLAG_COLORS)]
    if flag == paint:
        flag = FLAG_COLORS[(FLAG_COLORS.index(flag) + 1) % len(FLAG_COLORS)]
    return anchor(model, "CaixaCorreio", x, y0, z, ry=ry + between(x, z, 3, -6.0, 6.0), scale=round(between(x, z, 4, 0.92, 1.12), 3),
                  colors={"Caixa": paint, "Bandeira": flag})


# ---------------------------------------------------------------------------------------------------- trave

GOAL_POST = (0.4, 3.2, 0.4)  # o poste de hoje (também a Hitbox dele)
GOAL_ALPHA = 0.55  # a rede é uma folha transparente


def goal(model, x, y0, z, k, posts):
    """Âncora da Trave do lado k (-1: a de x - 20,6, de boca para +X; +1: a de x + 20,6, de boca para -X) com a Hitbox em cada um
    dos postes `posts` [(x, y, z)]: só ela colide (os blocos que colidiam, no mesmo lugar e do mesmo tamanho)."""
    anchor(model, "Trave", x, y0, z, ry=0 if k < 0 else 180, alphas={"Rede": GOAL_ALPHA})
    for px, py, pz in posts:
        hitbox(model, px, py, pz, *GOAL_POST)


# ---------------------------------------------------------------------------------------------------- balanço de pneu

def tire_swing(model, x, y0, z):
    """Âncora do Balanco (a Pivot no chão debaixo das cordas; o galho vem do -X, do tronco da árvore). Nada colide."""
    return anchor(model, "Balanco", x, y0, z)


# ---------------------------------------------------------------------------------------------------- toalha de praia

TOWEL_STRIPES = [(255, 255, 255), (255, 200, 61), (255, 111, 181), (60, 190, 230), (255, 90, 80), (130, 210, 130)]


def towel(model, x, y0, z, color):
    """Âncora da ToalhaPraia (2,2 x 4,4, o comprido no Z) na cor `color`; as listras, o giro (até 20 graus) e o tamanho (0,9 a 1,15)
    variam de toalha em toalha."""
    stripe = TOWEL_STRIPES[mix(x, z, 5) % len(TOWEL_STRIPES)]
    if stripe == tuple(color):
        stripe = TOWEL_STRIPES[(TOWEL_STRIPES.index(stripe) + 1) % len(TOWEL_STRIPES)]
    return anchor(model, "ToalhaPraia", x, y0, z, ry=between(x, z, 6, -20.0, 20.0), scale=round(between(x, z, 7, 0.9, 1.15), 3),
                  colors={"Toalha": tuple(color), "Listra": stripe})


# ---------------------------------------------------------------------------------------------------- bola de mato

SCRUB = (175, 135, 85)  # o tom de hoje da bola grande (a bolinha de trás é mais escura)


def tumbleweed(model, x, y0, z, d, angle):
    """Âncora da BolaMato (a bola de d de diâmetro e a bolinha de 0,6 d que ficava d * 0,45 dela, na direção `angle` em radianos no
    chão). Nada colide. O tom do mato varia um pouco de uma para outra."""
    k = between(x, z, 8, 0.88, 1.12)
    base = tuple(min(255, int(c * k)) for c in SCRUB)
    tones = {"Mato": base, "MatoEscura": tuple(int(c * 0.78) for c in base), "MatoClara": tuple(min(255, int(c * 1.2)) for c in base)}
    return anchor(model, "BolaMato", x, y0, z, ry=-math.degrees(angle), scale=round(d, 3),
                  colors={label: rgb for label, rgb in tones.items()})


# ---------------------------------------------------------------------------------------------------- telão de neon

SCREEN_REF = 14.0  # a largura da tela do modelo (a altura é 16:9 dela)
SCREEN_LOW = 0.4  # o fundo da moldura no modelo, acima do fio de neon de baixo


def neon_screen(model, t, sw, sh, y, back_z, border):
    """Âncora do TelaoNeon do prédio t: a moldura redonda atrás da tela (tela sw x sh no meio em y, a parede em back_z), esticada igual
    em X e Y (16:9 como a tela; a grossura fica), a faixa de neon na cor `glow` do prédio. A peça Screen em blocos (com as imagens) fica
    na frente, como antes."""
    s = sw / SCREEN_REF
    return anchor(model, "TelaoNeon", t["cx"], y - sh / 2 - border - SCREEN_LOW * s, back_z, ry=t["ry"], scale=(round(s, 4), round(s, 4), 1.0),
                  colors={"Neon": tuple(t["glow"])})


# ---------------------------------------------------------------------------------------------------- poça de lava

def lava_look(x, z):
    """O giro (até 14 graus) e a escala de cada lado (0,88 a 1) da PocaLava em (x, z), da conta fixa do lugar: (ry, sx, sz)."""
    return between(x, z, 9, -14.0, 14.0), round(between(x, z, 10, 0.88, 1.0), 3), round(between(x, z, 11, 0.88, 1.0), 3)


def lava_pool(model, x, y0, z, color):
    """Âncora da PocaLava (14 x 10) na cor `color`: o giro e o tamanho de cada lado variam (lava_look); nunca passa da área de 16 x 12
    que a zona reserva para a poça. Nada colide."""
    ry, sx, sz = lava_look(x, z)
    return anchor(model, "PocaLava", x, y0, z, ry=ry, scale=(sx, 1.0, sz), colors={"Lava": tuple(color)})
