"""
Os carros parados no tamanho do boneco (o dono: "os carros ... estão muito pequenos"): na escala SCALE o teto chega na altura da cabeça
do boneco (5,3 studs), a mesma da viatura. O mapa sorteia e reserva os lugares com a escala antiga (props.CAR_SCALE), para nada mais sair
do lugar; aqui, no fim, com o mapa inteiro montado, cada carro cresce onde está ou no lugar livre mais perto, do jeito que estava ou, se
assim não couber, atravessado no mesmo lugar (os das mansões, na frente da porta). O que não couber sai (o do posto, entre as bombas):
nenhum atravessa muro, bomba, árvore, calçada, pista ou ruazinha. Não sorteia nada que mude o resto do mapa.
"""
import math

import common
import props
import small_shops
import world

SCALE = 1.45
CLEAR = 0.3  # a folga (studs) entre o carro e o que está em volta
KERB = 0.9  # a folga até a calçada e a pista (a Hitbox, um pouco menor que o modelo, fica a 1)
STEP = 0.25  # de quanto em quanto se procura o lugar
TURNS = ((0.0, 6.0), (90.0, 2.0))  # (giro a mais, até quantos studs do lugar de hoje): como estava; e atravessado
HEIGHT = 3.75  # a altura do carro mais alto, na escala 1 (models.json)
SEED = 112  # a semente dos tons das peças em blocos (common.reseed; veja common.PART_SEEDS)
# o chão que não é lugar de carro parado: a pista e a pintura dela, a calçada, o meio-fio, as ruazinhas das casinhas e a travessa inteira, com o fim
# dela (travessas.py)
STREET = {"Avenue", "Apron", "Sidewalk", "Curb", "CurbRound", "Zebra", "Lane", "SideStreet", "CornerWalk", "SquareRing", "SquareEdge", "SquareFloor",
          "SquareWalk", "SandDrift", "DirtRoad", "DirtTip", "SeaDeckTip"}
GROUND = STREET | {"Ruazinha", "Manhole"}


def _corners(x, z, w, d, ry):
    r = math.radians(ry)
    c, s = math.cos(r), math.sin(r)
    return (x, z), ((c, -s), (s, c)), (w / 2, d / 2)


def _boxes_touch(a, b):
    """Duas caixas giradas no chão, (meio, (eixo u, eixo v), (meio-lado u, meio-lado v)), se tocam? (eixos separadores)"""
    (ax, az), ua, ha = a
    (bx, bz), ub, hb = b
    dx, dz = bx - ax, bz - az
    for ux, uz in (*ua, *ub):
        reach = sum(h * abs(ux * vx + uz * vz) for (vx, vz), h in zip(ua, ha)) + sum(h * abs(ux * vx + uz * vz) for (vx, vz), h in zip(ub, hb))
        if abs(dx * ux + dz * uz) >= reach:
            return False
    return True


def touches(shape, x, z, w, d, ry, y0, high):
    """A caixa do carro (w x d no chão, girada ry, de y0 até high) toca a peça `shape` (world._walk_shape)? A bola conta como bola: o
    carro cabe embaixo da copa de uma árvore."""
    lo, hi = shape[-2], shape[-1]
    if hi <= y0 or lo >= high:
        return False
    here = _corners(x, z, w, d, ry)
    if shape[0] == "circle":
        (cx, cz), r = shape[1], shape[2]
        gap = [max(0.0, abs((cx - x) * ux + (cz - z) * uz) - h) for (ux, uz), h in zip(here[1], here[2])]
        up = 0.0
        if abs((hi - lo) - 2 * r) < 1e-6:  # bola
            mid = (lo + hi) / 2
            up = max(0.0, y0 - mid, mid - high)
        return gap[0] ** 2 + gap[1] ** 2 + up ** 2 < r * r
    return _boxes_touch(here, (shape[1], shape[2], shape[3]))


def _parked(root):
    """[(pai, carro)] de todo ParkedCar embaixo de `root`."""
    out = []
    for child in root.children:
        if child.cls == "Model" and child.name == "ParkedCar":
            out.append((root, child))
        elif child.cls in ("Model", "Folder"):
            out += _parked(child)
    return out


def _shapes(roots, skip):
    """[(nome, forma, raio que cobre o pé)] das peças que contam, fora as do carro `skip`."""
    mine = {id(p) for p in skip.children}
    return [(p.name, shape, cover) for p, shape, cover in world._walk_parts(roots) if id(p) not in mine]


def free(shapes, x, z, ry, y0, s=SCALE):
    """Um carro na escala s cabe em (x, z), girado ry, sem tocar nada (com CLEAR de folga)?"""
    w, d = (c * s + 2 * CLEAR for c in props.CAR_DRAWN)
    more = 2 * (KERB - CLEAR)
    far = math.hypot(w + more, d + more) / 2
    for name, shape, cover in shapes:
        (cx, cz) = shape[1]
        if (cx - x) ** 2 + (cz - z) ** 2 > (far + cover) ** 2:
            continue
        if name in GROUND:  # conta em qualquer altura
            m = more if name in STREET else 0.0
            if touches((*shape[:-2], y0 - 1.0, y0 + 1.0), x, z, w + m, d + m, ry, y0, y0 + 1.0):
                return False
        elif shape[-1] > y0 + world.WALK["step"] and touches(shape, x, z, w, d, ry, y0 + world.WALK["step"], y0 + HEIGHT * s + 0.1):
            return False
    return True


def _steps(reach):
    """Os passos (dx, dz) em volta do lugar de hoje, até `reach`, do mais perto para o mais longe."""
    n = round(reach / STEP)
    steps = [(i * STEP, j * STEP) for i in range(-n, n + 1) for j in range(-n, n + 1)]
    return sorted((s for s in steps if math.hypot(*s) <= reach), key=lambda s: (round(math.hypot(*s), 6), s))


def grow(roots):
    """Leva cada carro parado de `roots` à escala SCALE. Devolve [(modelo, (x, z, giro) de antes, (x, z, giro) de agora ou None se saiu)]."""
    done, tries = [], [(turn, dx, dz) for turn, reach in TURNS for dx, dz in _steps(reach)]
    around = max(reach for _, reach in TURNS) + math.hypot(*props.CAR_DRAWN) * SCALE / 2 + KERB * 2  # até onde uma peça pode atrapalhar
    state = common.RNG.getstate()
    common.reseed(SEED)
    try:
        for root in roots:
            for parent, old in _parked(root):
                spec = old.spec
                x, z, ry, y0 = spec["x"], spec["z"], spec["ry"], spec["y0"]
                shapes = [s for s in _shapes(roots, old) if math.dist(s[1][1], (x, z)) <= around + s[2]]
                place = next(((x + dx, z + dz, ry + turn) for turn, dx, dz in tries if free(shapes, x + dx, z + dz, ry + turn, y0)), None)
                at = parent.children.index(old)
                small_shops._forget(old)
                del parent.children[at]
                if place:
                    props.car(parent, *place, y0=y0, s=SCALE, **{k: spec[k] for k in ("color", "rusty", "neon", "model")})
                    parent.children.insert(at, parent.children.pop())
                done.append((spec["model"], (x, z, ry), place))
    finally:
        common.RNG.setstate(state)
    return done
