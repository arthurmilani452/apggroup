"""
Esconderijos e bueiros da fuga (plano 2026-12-22-avenida-fuga, Task 5; Config.Escape.Hide e Sewer), nas zonas 2 a 6:
  Map.Hideouts  Hideout_<n>: peça fantasma no meio de cada lixeira da calçada e de arbustos novos no gramado de fora dela, com os
                atributos Zone e Kind ("Lixeira" | "Arbusto") e o HidePrompt.
  Map.Sewers    Sewer_<n>: peça fantasma em cima de cada bueiro da pista, com o atributo Zone e o SewerPrompt. Cada zona tinha um
                bueiro só; aqui entra o segundo, longe do primeiro (o túnel precisa de dois).
O Game/Escape liga os prompts e decide tudo; a tela só troca o texto (PromptFilter, atributos ActionKey e ObjectKey).
Nada aqui sorteia: as peças do mapa já montadas decidem onde cada coisa fica, então o resto do mapa não muda.
"""
import math

import common
import decor
import nature
import shops
import small_shops
import travessas
import world
from rbxlx import Inst
from swap import anchor

ZONES = (2, 3, 4, 5, 6)
PER_ZONE = (4, 6)  # Config.Escape.Hide.PerZone
BUSHES = 2  # arbustos novos por zona
BUSH_D = 4.2  # o arbusto grande da praça: alto o bastante para esconder alguém
BUSH_COLOR = (70, 150, 70)
BUSH_SINK = 0.3
SKY = 60.0  # nada em cima do arbusto até esta altura: assim ele nunca nasce dentro de uma loja nem embaixo de uma cobertura
BUSH_Z = (39.0, 42.0, 45.0, 48.0, 51.0)  # |z| em que se tenta um arbusto (logo depois da calçada, nunca no fundo do quintal)
BUSH_FREE = 3.2  # raio livre em volta do arbusto (studs)
APART = 24.0  # distância mínima entre dois esconderijos
DOOR_FREE = 14.0  # e da porta de uma loja
SEWER_APART = 70.0  # o segundo bueiro fica a pelo menos isto do primeiro
REACH = 7.0  # o alcance do prompt


def _zone(x):
    return int((x - world.X0) // world.ZL) + 1


def _around(shapes):
    """Cada pé com o centro e o raio do círculo em volta dele: o que está longe sai na primeira conta."""
    return [(*s[1], s[2] if s[0] == "circle" else math.hypot(*s[3]), s) for s in shapes]


def _circle_free(obstacles, x, z, r):
    """O círculo de raio r em (x, z) não toca nenhum pé da lista (de _around)?"""
    near = [s for cx, cz, reach, s in obstacles if (cx - x) ** 2 + (cz - z) ** 2 <= (reach + r + 0.01) ** 2]
    n = 6
    for k in range(n):
        a = math.pi * k / n
        dx, dz = math.cos(a) * r, math.sin(a) * r
        if any(world._span_hit((x - dx, z - dz), (x + dx, z + dz), shape, 0.0) for shape in near):
            return False
    return True


def _prompt(ghost, name, action, obj):
    p = Inst("ProximityPrompt", name, ActionText="Esconder" if name == "HidePrompt" else "Entrar",
             ObjectText={"HIDE_Lixeira": "Lixeira", "HIDE_Arbusto": "Arbusto"}.get(obj, "Bueiro"),
             MaxActivationDistance=REACH, HoldDuration=0.0, RequiresLineOfSight=False)
    p.attributes["For"] = "All"
    p.attributes["ActionKey"] = action
    p.attributes["ObjectKey"] = obj
    ghost.add(p)


def _hide_model(model, old, name, x, z):
    """A âncora de `model` (lixeira ou arbusto) passa a trocar pelo modelo de esconder, que tem o mesmo tamanho e os mesmos rótulos de
    cor (art/blender/Fuga.py), com a frente (o -Z: os olhinhos da lixeira, o vão escuro do arbusto) virada para a rua: é o que diz
    "dá para entrar aqui" a quem corre pela calçada."""
    ry = 0 if z > 0 else 180
    model.attributes["Model3D"] = name
    ghost = next(c for c in model.children if c.name == "Anchor")
    ax, ay, az = ghost.props["CFrame"].p
    ghost.props["CFrame"] = common.CF.angles(ax, ay, az, 0, math.radians(ry), 0)
    k = next(i for i, a in enumerate(common.ANCHORS) if a[0] == old and abs(a[1][0] - x) < 1e-6 and abs(a[1][2] - z) < 1e-6)
    common.ANCHORS[k] = (name, common.ANCHORS[k][1], ry, common.ANCHORS[k][3])


def _bush(deco, x, z, ground):
    """O arbusto de esconder, um pouco enterrado (as bolas do modelo encostam no chão só por um ponto). Os blocos: a bola grande e a
    menor do lado, no +X do modelo. Nada colide nem sorteia."""
    y0, side = ground - BUSH_SINK, 1 if z > 0 else -1
    m = Inst("Model", "Bush")
    decor.B(m, "Bush", x, y0 + BUSH_D * 0.32, z, BUSH_D, BUSH_COLOR, "LeafyGrass", exact=True)
    decor.B(m, "Bush", x + side * BUSH_D * 0.4, y0 + BUSH_D * 0.22, z, BUSH_D * 0.7, tuple(int(c * 0.85) for c in BUSH_COLOR),
            "LeafyGrass", exact=True)
    anchor(m, "Arbusto2", x, y0, z, scale=BUSH_D / nature.BUSH_D, colors=nature.tones(BUSH_COLOR, "Folha"))
    _hide_model(m, "Arbusto2", "ArbustoEsconde", x, z)
    deco.add(m)


def build_hideouts(m, solid, walkways, police_folder):
    """Põe em `m` (o Map) as pastas Hideouts e Sewers. solid: as outras pastas com peças (lojas, golpes grandes)."""
    parts = world._walk_parts([m, police_folder, *solid])
    ground = world.FLOOR
    # o que o arbusto não pode encostar: o que passa do degrau, e as pistas dos pedestres
    sand = [world._walk_shape(p) for p in next(c for c in m.children if c.name == "Critters").children if p.name == "Areia"]  # dos caranguejos
    obstacles = _around([shape for p, shape, _ in parts if shape[-1] > ground + world.WALK["step"] and shape[-2] < ground + 6.0] + sand)
    roofs = _around(shape for p, shape, _ in parts if ground + 6.0 <= shape[-2] < ground + SKY)
    lanes = _around(world._walk_shape(p) for p in walkways.children)
    doors = [(shops.center_x(sid), shops.SIDE[sid]) for sid in common.SHOPS]
    small = [(small_shops.center_x(sid), spec["side"]) for sid, spec in small_shops.SHOPS.items()]
    bank = travessas.BANK  # a praça do Banco Cofrão é baixa e livre: o arbusto não nasce nela
    hides, sewers, deco = Inst("Folder", "Hideouts"), Inst("Folder", "Sewers"), Inst("Model", "HideoutDecor")
    street = next(c for c in m.children if c.name == "StreetLife")
    ave = next(c for c in m.children if c.name == "AvenueDecor")
    bins, owner = [], {}
    for model in street.children:
        if model.name == "Bin":
            x, y, z = next(c for c in model.children if c.name == "Bin").props["CFrame"].p
            bins.append((x, y, z))
            owner[x, y, z] = model
    n = 0
    for zone in ZONES:
        here = [("Lixeira", x, y, z) for x, y, z in sorted(bins) if _zone(x) == zone][:PER_ZONE[1] - BUSHES]
        x0 = world.zone_x0(zone)
        spots = [(x0 + dx, side * z) for z in BUSH_Z for side in (-1, 1) for dx in range(18, int(world.ZL) - 17, 4)]
        spots = [(x, z) for x, z in spots
                 if _circle_free(obstacles, x, z, BUSH_FREE) and _circle_free(lanes, x, z, BUSH_FREE)
                 and _circle_free(roofs, x, z, BUSH_FREE)
                 and all(side * z < 0 or abs(x - cx) >= DOOR_FREE for cx, side in doors + small)
                 and all(abs(x - cx) >= travessas.MOUTH + BUSH_FREE for cx, _ in travessas.mouths())
                 and not (z * bank["side"] > 0 and bank["lot"][0] - BUSH_FREE < x < bank["lot"][1] + BUSH_FREE)]
        for _ in range(BUSHES):  # o lugar mais longe dos esconderijos que já existem (empate: o primeiro da lista)
            best, best_d = None, APART
            for x, z in spots:
                d = min((math.hypot(x - hx, z - hz) for _, hx, _, hz in here), default=1e9)
                if d > best_d + 1e-6:
                    best, best_d = (x, z), d
            if best is None:
                break
            x, z = best
            _bush(deco, x, z, ground)
            here.append(("Arbusto", x, ground + BUSH_D * 0.4, z))
        if len(here) < PER_ZONE[0]:
            raise RuntimeError(f"zona {zone}: só {len(here)} esconderijos")
        for kind, x, y, z in here:
            n += 1
            if kind == "Lixeira":
                _hide_model(owner[x, y, z], "Lixeira", "LixeiraEsconde", x, z)
            g = common.ghost(hides, f"Hideout_{n}", round(x, 3), round(y, 3), round(z, 3), 1.0, 1.0, 1.0)
            g.attributes["Zone"], g.attributes["Kind"] = zone, kind
            _prompt(g, "HidePrompt", "HIDE_PROMPT", f"HIDE_{kind}")

    # bueiros: o que já existe em cada zona e mais um
    rims = [p for hole in ave.children if hole.name == "RoadManhole" for p in hole.children if p.name == "Manhole"]
    paint = [(p, shape) for p, shape, _ in parts]
    clear = decor.CROSSWALK_HALF + decor.MANHOLE_D / 2 + 0.5
    k = 0
    for zone in ZONES:
        own = [p for p in rims if _zone(p.props["CFrame"].p[0]) == zone]
        fx, _, fz = own[0].props["CFrame"].p
        x0 = world.zone_x0(zone)
        spots = [(x0 + dx, side * 9.0) for dx in range(20, int(world.ZL) - 19, 3) for side in ((-1, 1) if fz > 0 else (1, -1))]
        spots.sort(key=lambda s: -math.hypot(s[0] - fx, s[1] - fz))
        for x, z in spots:
            if math.hypot(x - fx, z - fz) < SEWER_APART:
                raise RuntimeError(f"zona {zone}: nenhum lugar para o segundo bueiro")
            if any(abs(x - cx) < clear for cx, _ in doors) or any(abs(x - cx) < travessas.MOUTH + clear for cx, _ in travessas.mouths()):
                continue
            # nem embaixo de carro, nem em cima de poça ou de pintura (o que está na altura da pista até 4 studs)
            if any(shape[-1] > world.ROAD + 0.02 and shape[-2] < world.ROAD + 4.0
                   and world._span_hit((x - 1.9, z), (x + 1.9, z), shape, 1.9) for p, shape in paint):
                continue
            rim = travessas.manhole(ave, zone, x, z)
            if zone == 4:
                rim.attributes["Steam"] = True  # o vapor da Cidade Neon, como no primeiro
            own.append(rim)
            break
        for p in own:
            x, y, z = p.props["CFrame"].p
            k += 1
            g = common.ghost(sewers, f"Sewer_{k}", round(x, 3), round(world.ROAD + 0.1, 3), round(z, 3), 1.0, 0.2, 1.0)
            g.attributes["Zone"] = zone
            _prompt(g, "SewerPrompt", "SEWER_PROMPT", "SEWER_NAME")
    m.add(deco)
    m.add(hides)
    m.add(sewers)
    return hides, sewers
