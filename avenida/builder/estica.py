"""
A avenida mais larga e mais comprida (pedido do dono: "aumentar as ruas em si", "mais estendida"): a conta que leva cada ponto do mapa de
antes para o de agora, num lugar só.

O que cresceu:
  a largura      a pista foi de 36 para 48 e cada calçada de 5 para 10: tudo que fica atrás da calçada anda LADO studs para fora
  o comprimento  cada zona foi de 200 para 240: uma TIRA de 40 studs entra em cada um dos CORTES, um por zona. Nos seis primeiros passa a
                 travessa da zona (travessas.py); nos dois da Montanha e do Vulcão, só o respiro entre as obras

X(x) e Z(z) são a conta: X soma uma tira por corte à esquerda do ponto, Z soma LADO para fora de quem está além da pista. Entre dois cortes
tudo anda junto e rígido: a casinha, a cerca, a ruazinha e o carro dela continuam no mesmo lugar uns dos outros. Os cortes ficam onde nenhum
prédio nem nenhuma loja passa (o test_estica.py confere).

Como o mapa é montado (world.build_world): as zonas, a calçada e o gramado sorteiam os lugares na planta de antes (planta_velha: as medidas
antigas valem só ali dentro, por isso os números soltos dos biomas do world.py, 26, 28, 240..., são da planta de antes), e abrir() leva o
resultado para a planta de agora, com as contas do build (common.BOXES e ANCHORS, o gramado e as reservas do Placer) acompanhando. A pista,
o meio-fio, as calçadas, as linhas, os postes, os arcos, os varais e tudo o que tem lugar por conta (as lojas, o museu, as bases, os muros, o
horizonte) são desenhados direto na planta de agora.
"""
import math
from contextlib import contextmanager

import common
from common import ANCHORS, BOXES
from rbxlx import CF

CORTES = (242.0, 337.0, 451.0, 737.0, 866.5, 1070.0, 1253.0, 1529.0)  # x da planta de antes, um por zona
TIRA = 40.0  # quanto cada corte abre
LADO = 11.0  # quanto o que fica atrás da calçada anda para fora
RUA = 18.0  # |z| da beira da pista de antes: daí para dentro nada anda de lado
MAR = 72.0  # |z| da ponta do píer de antes: daí para fora, na Praia, anda 1 a mais (a linha da água foi de 80 para 92, múltiplo do voxel de 4)


def X(x):
    """O x de agora de um x da planta de antes."""
    return x + TIRA * sum(1 for c in CORTES if x > c)


def Z(z, mar=False):
    """O z de agora de um z da planta de antes, na avenida (as bases e a praça não andam). mar: o ponto é da Praia."""
    if abs(z) <= RUA:
        return z
    return z + math.copysign(LADO + (1.0 if mar and abs(z) >= MAR else 0.0), z)


# ------------------------------------------------------------------ a planta de antes

MAPA = dict(AvenueLength=1600, AvenueWidth=36, ZoneLength=200, ZoneWidth=240)
LOJAS = dict(Pastelaria=(1, 150), Quiosque=(2, 350), Posto=(3, 550), Eletronicos=(4, 750), Joalheria=(5, 950))
CHAO = dict(Shore=80, Extent=(-272, 1712, 272))


def _medidas():
    """[(módulo, {nome: valor de antes})]: as constantes dos módulos que os biomas, a calçada e o gramado leem na planta de antes."""
    import acabamento
    import decor
    import lawn
    import neon
    import shops
    import world
    import zipline
    x0 = common.MAP["AvenueStartX"]
    return [
        (world, dict(ZL=200, ZW=240, HALF=120, ROAD_HALF=18, EDGE=260, WALK0=18.9, WALK1=23.95, LAMP_Z=(18.9 + 23.95) / 2, BARRIER_X=x0 + 1000,
                     LAMP_X={side: [x0 + first + 40 * k for k in range(25)] for side, first in ((1, 20), (-1, 10))})),
        (lawn, dict(ZL=200, BARRIER_X=x0 + 1000, STREET=26.0, VIEWS=lawn.views(200), SITE_BOUNDS=lawn.site_bounds(200, 245.0))),
        (acabamento, dict(ZL=200)),
        (shops, dict(EDGE=24)),
        (decor, dict(TREE_WALLS=(-260, 1700, 260), TREE_STREET=24)),
        (neon, dict(STALL_Z=(25.5, 31.0))),
        (zipline, dict(MOUND=dict(zipline.MOUND, x=200.0, z=212.0), LANDING=(358.0, 62.0))),
    ]


@contextmanager
def planta_velha():
    """Aqui dentro o gerador desenha na planta de antes: as medidas antigas entram no lugar das novas e voltam na saída."""
    dicts = [(common.MAP, MAPA), (common.SHOPS, LOJAS), (common.TERRAIN, CHAO)]
    saved = [(d, {k: d[k] for k in old}) for d, old in dicts]
    mods = [(mod, old, {k: getattr(mod, k) for k in old}) for mod, old in _medidas()]
    try:
        for d, old in dicts:
            d.update(old)
        for mod, old, _ in mods:
            for k, v in old.items():
                setattr(mod, k, v)
        yield
    finally:
        for d, now in saved:
            d.update(now)
        for mod, _, now in mods:
            for k, v in now.items():
                setattr(mod, k, v)


# ------------------------------------------------------------------ as contas do build acompanham

def _chave(name, p):
    return name, round(p[0], 3), round(p[1], 3), round(p[2], 3)


class Contas:
    """Onde está, em common.BOXES e common.ANCHORS, a linha de cada peça: para mover (mover) ou tirar do mapa (esquecer) uma peça com tudo o
    que tem dentro. Uma peça sem linha é erro: a conta de vista, de peso e de cintilação sairia errada."""

    def __init__(self):
        self.caixas, self.ancoras = {}, {}
        for i, b in enumerate(BOXES):
            self.caixas.setdefault(_chave(b[0], b[1]), []).append(i)
        for i, a in enumerate(ANCHORS):
            self.ancoras.setdefault(_chave("", a[1]), []).append(i)
        self.fora = set()  # as linhas de BOXES que saem (feche)
        self.ancoras_fora = set()
        self.movidas = {}  # a linha de cada peça que já andou (em BOXES, em ANCHORS)

    @staticmethod
    def _acha(onde, name, p, tabela):
        """A linha da peça `name` com o centro em p (na borda do arredondamento, a do lado)."""
        lista = onde.get(_chave(name, p))
        if not lista:
            for key, achados in onde.items():
                if key[0] == name and achados and all(abs(a - b) < 2e-3 for a, b in zip(key[1:], p)):
                    lista = achados
                    break
        if not lista:
            raise RuntimeError(f"{name} em {p}: fora de common.{tabela}")
        return lista.pop()

    def _linhas(self, inst, p):
        """(a linha em BOXES, a linha em ANCHORS ou None) de uma peça com o centro em p."""
        return (self._acha(self.caixas, inst.name, p, "BOXES"),
                self._acha(self.ancoras, "", p, "ANCHORS") if inst.name == "Anchor" else None)

    def mover(self, inst, dx, dz):
        """Leva `inst` (Model ou peça) (dx, dz) studs, com tudo o que tem dentro."""
        at = inst.props.get("CFrame")
        if at is not None and inst.cls != "Attachment":
            x, y, z = at.p
            para = (x + dx, y, z + dz)
            i, k = self.movidas.get(id(inst)) or self._linhas(inst, at.p)
            BOXES[i] = (BOXES[i][0], para, *BOXES[i][2:])
            if k is not None:
                ANCHORS[k] = (ANCHORS[k][0], para, *ANCHORS[k][2:])
            self.movidas[id(inst)] = (i, k)
            inst.props["CFrame"] = CF(*para, at.r)
        spec = getattr(inst, "spec", None)
        if isinstance(spec, dict) and "x" in spec and "z" in spec:  # o carro parado (props.car): o carros.grow monta outro no lugar
            inst.spec = dict(spec, x=spec["x"] + dx, z=spec["z"] + dz)
        for child in inst.children:
            self.mover(child, dx, dz)

    def esquecer(self, inst):
        """Marca as linhas de `inst` e de tudo o que tem dentro para sair (feche): a peça vai sair do mapa."""
        at = inst.props.get("CFrame")
        if at is not None and inst.cls != "Attachment":
            i, k = self.movidas.get(id(inst)) or self._linhas(inst, at.p)
            self.fora.add(i)
            if k is not None:
                self.ancoras_fora.add(k)
        for child in inst.children:
            self.esquecer(child)

    def feche(self):
        """Tira as linhas marcadas; os pedaços do gramado (lawn.PIECES, de índice a índice em BOXES) acompanham."""
        import lawn
        antes = [0]
        for i in range(len(BOXES)):
            antes.append(antes[-1] + (i in self.fora))
        lawn.PIECES[:] = [(a - antes[a], b - antes[b]) for a, b in lawn.PIECES if b - antes[b] > a - antes[a]]
        BOXES[:] = [b for i, b in enumerate(BOXES) if i not in self.fora]
        ANCHORS[:] = [a for i, a in enumerate(ANCHORS) if i not in self.ancoras_fora]


def lugar(inst):
    """(x, z) de onde uma peça fica: a primeira Anchor dentro dela, ou o meio das peças dela."""
    if inst.cls != "Model":
        return inst.props["CFrame"].p[0], inst.props["CFrame"].p[2]
    pontos = []

    def visita(i):
        for c in i.children:
            if c.name == "Anchor":
                pontos.insert(0, ("ancora", c.props["CFrame"].p))
            elif c.props.get("CFrame") is not None and c.cls != "Attachment":
                pontos.append(("peça", c.props["CFrame"].p))
            visita(c)

    visita(inst)
    achadas = [p for tipo, p in pontos if tipo == "ancora"] or [p for _, p in pontos]
    if not achadas:
        raise RuntimeError(f"{inst.name}: nenhuma peça dentro")
    return sum(p[0] for p in achadas) / len(achadas), sum(p[2] for p in achadas) / len(achadas)


PRAIA = (245.0, 445.0)  # a zona 2 na planta de antes: a do mar


def destino(x, z):
    """(dx, dz) de quem estava em (x, z)."""
    return X(x) - x, Z(z, mar=PRAIA[0] <= x < PRAIA[1]) - z


def _retangulo(r):
    """Uma reserva do Placer: a de um enfeite anda rígida, pelo meio; a comprida (o mar da Praia) estica com a zona."""
    x0, z0, x1, z1 = r
    if x1 - x0 > 60:
        return X(x0), Z(z0), X(x1), Z(z1)
    dx, dz = destino((x0 + x1) / 2, (z0 + z1) / 2)
    return x0 + dx, z0 + dz, x1 + dx, z1 + dz


def abrir(grupos, pl):
    """Leva da planta de antes para a de agora cada peça dos `grupos` (os Models Zone<n>Decor e o Boulevard) e as reservas do Placer `pl`:
    cada Model ou peça solta anda inteira, pelo lugar dela."""
    import lawn
    contas = Contas()
    for grupo in grupos:
        for peca in grupo.children:
            contas.mover(peca, *destino(*lugar(peca)))
    lawn.REPLACED[:] = [(x + destino(x, z)[0], z + destino(x, z)[1]) if x >= common.MAP["AvenueStartX"] else (x, z) for x, z in lawn.REPLACED]
    copas = {r: c for r, c in pl.crowns}
    pl.crowns = [(_retangulo(r), (c[0] + destino(*c)[0], c[1] + destino(*c)[1])) for r, c in copas.items()]
    pl.rects = [_retangulo(r) for r in pl.rects]
    pl.sidewalk = [(s, X(a), X(b)) for s, a, b in pl.sidewalk]
    return contas
