#!/usr/bin/env python3
"""
Confere o chão de terreno num servidor do Roblox de verdade (Open Cloud, Luau Execution), porque os testes do
Lune e a prévia não sabem como o motor desenha o terreno (o sólido aparece 2 studs acima do topo do bloco, o
FillCylinder arredonda para o voxel, a borda do material se mistura).

    python3 avenida/tools/smoke/terrain_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/terrain_check.py --script   # só imprime o script Luau que seria enviado

Monta um script só: os blocos Config.Map, Config.Terrain, Config.Shops e Config.SmallShops do Config.luau, o TerrainPlan.luau e o
TerrainBuilder.luau de verdade (com os require trocados), roda TerrainBuilder.Init() num servidor e mede com
raycast (só no Terrain): chão seco no nível certo em cerca de 60 pontos (praça, bases, pisos, caminhos, zonas,
pista, calçadas, loja), sem grama animada embaixo dos pisos, água do mar e dos lagos no nível certo, o perfil da
beira da praia, os morros e onde o material muda em cada divisa de zona. A sessão roda a versão PUBLICADA do lugar
mas não roda os scripts dele; a física não roda (o raycast é a verdade de colisão).
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import luau_exec  # noqa: E402
from common import MAP, SHOPS, TERRAIN  # noqa: E402
from shops import SIDE  # noqa: E402

SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
GAME = os.path.join(AVENIDA, "src", "ServerScriptService", "Game")

DRY = (TERRAIN["Top"] - 0.10, TERRAIN["Top"] + 0.04)  # chão seco: perto de -0,05 e abaixo do piso das peças (0,05)
WATER = (TERRAIN["WaterTop"] - 0.05, TERRAIN["WaterTop"] + 0.05)
VOXEL = int(re.search(r"^\tVoxel = (\d+)", open(os.path.join(SHARED, "Config.luau"), encoding="utf-8").read(), re.M).group(1))


def seam_ok(first, x):
    """A divisa da zona em x é medida no chão: o TerrainPlan põe o bloco da zona na grade de voxels (snap: x arredondado
    para um múltiplo de VOXEL) e o motor decide o material de cada voxel inteiro, então o material pode mudar até
    meio voxel (2 studs) para cada lado dessa divisa na grade, e qual dos dois lados vale muda com a linha (medido
    com a divisa em x=245: a grade fica em 244 e a areia começa em 242 numa linha e em 246 em outra). Não é erro do plano nem do motor."""
    snapped = math.floor(x / VOXEL + 0.5) * VOXEL
    return first is not None and abs(first - snapped) <= VOXEL / 2


# linhas (z) onde a divisa é medida: na Praia só |z| < 80 (areia seca), fora do chão da rua; uma mancha pode cair numa linha, então
# basta 3 de 4 linhas certas
SEAM_LINES = {True: (51, 75, -55, -79), False: (51, 161, -55, -181)}
BUMPY = {"Rock", "Basalt", "Slate", "CrackedLava", "Ice"}  # superfície ondulada (medido): só em manchas e morros
BUMPY_RANGE = 1.3


def config_blocks():
    text = open(os.path.join(SHARED, "Config.luau"), encoding="utf-8").read()
    out = ["local Config = {}"]
    for name in ("Map", "Terrain", "Shops", "SmallShops"):
        m = re.search(rf"^Config\.{name} = \{{\n.*?^\}}\n", text, re.M | re.S)
        out.append(m.group(0))
    return "\n".join(out)


def inline_plan():
    src = open(os.path.join(SHARED, "TerrainPlan.luau"), encoding="utf-8").read()
    src = src.replace("export type", "type")
    src = re.sub(r"\nreturn TerrainPlan\s*$", "\n", src)
    return src


def inline_builder():
    src = open(os.path.join(GAME, "TerrainBuilder.luau"), encoding="utf-8").read()
    src = src.replace("require(ReplicatedStorage.Shared.Config)", "Config")
    src = src.replace("require(ReplicatedStorage.Shared.TerrainPlan)", "TerrainPlan")
    src = src.replace("TerrainPlan.Item", "any")
    return "local TerrainBuilder = (function()\n" + src + "\nend)()"


def plot_point(ang, u, w):
    th = math.radians(ang)
    cx, cz = MAP["PlotRadius"] * math.cos(th), MAP["PlotRadius"] * math.sin(th)
    r = math.atan2(-math.cos(th), -math.sin(th))
    return cx + u * math.cos(r) + w * math.sin(r), cz - u * math.sin(r) + w * math.cos(r)


def probes():
    """(nome, x, z, o que se espera): "dry" chão seco no nível; "pad" seco e sem Grass; "water" água no nível."""
    x0, zl = MAP["AvenueStartX"], MAP["ZoneLength"]
    beach = x0 + zl * 1
    out = [("praça centro", 0, 0, "pad"), ("praça borda", 36, -24, "pad"), ("ferro-velho", -26, -24, "pad")]
    pads = {"Walk": (0, 17), "HousePad": (0, -14), "FarmPad": (-20, 8)}
    for i, ang in enumerate(MAP["PlotAngles"], 1):
        out.append((f"base {i} centro", *plot_point(ang, 10, 0), "dry"))
        for name, (u, w) in pads.items():
            out.append((f"base {i} {name}", *plot_point(ang, u, w), "pad"))
        th = math.radians(ang)
        out.append((f"caminho {i}", 85 * math.cos(th), 85 * math.sin(th), "pad"))
    for n in range(1, MAP["ZoneCount"] + 1):
        zx = x0 + zl * (n - 1)
        out.append((f"zona {n} pista", zx + 100, 0, "pad"))
        out.append((f"zona {n} beira da pista", zx + 100, -(MAP["AvenueWidth"] / 2 - 1), "pad"))
        out.append((f"zona {n} calçada", zx + 60, MAP["AvenueWidth"] / 2 + 5, "pad"))
        if n != 2:
            out.append((f"zona {n} longe", zx + 100, 150, "dry"))
            out.append((f"zona {n} longe sul", zx + 70, -200, "dry"))
    out += [("praia areia", beach + 100, 60, "dry"), ("praia areia sul", beach + 140, -60, "dry"),
            ("mar raso", beach + 100, TERRAIN["Shore"] + 6, "water"), ("mar fundo", beach + 100, 160, "water"),
            ("mar fundo sul", beach + 60, -200, "water"), ("mar fora do muro", beach + 100, 400, "water")]
    for k, (px, pz, sx, sz) in enumerate(TERRAIN["Ponds"], 1):
        out.append((f"lago {k}", px, pz, "water"))
        out.append((f"lago {k} beira", px - sx / 2 - 4, pz, "dry"))
    for sid, (zone, start) in SHOPS.items():
        out.append((f"loja {sid}", x0 + start, SIDE[sid] * 53, "pad"))
    return out


def build_script():
    lines = [config_blocks(), inline_plan(), inline_builder()]
    pts = ",\n".join(f'\t{{ "{name}", {x:.3f}, {z:.3f} }}' for name, x, z, _ in probes())
    beach = MAP["AvenueStartX"] + MAP["ZoneLength"]
    seams = ",\n".join(f"\t{{ {MAP['AvenueStartX'] + MAP['ZoneLength'] * k}, {z} }}" for k in range(1, 5) for z in SEAM_LINES[k <= 2])
    lines.append(f"""
local POINTS = {{
{pts}
}}
local SEAMS = {{
{seams}
}}
local BEACH_X = {beach + 100}
local terrain = workspace.Terrain
local started = os.clock()
TerrainBuilder.Init()
local fillMs = (os.clock() - started) * 1000
task.wait(3) -- o motor monta a colisão do terreno logo depois
local solidOnly = RaycastParams.new()
solidOnly.FilterType = Enum.RaycastFilterType.Include
solidOnly.FilterDescendantsInstances = {{ terrain }}
solidOnly.IgnoreWater = true
local withWater = RaycastParams.new()
withWater.FilterType = Enum.RaycastFilterType.Include
withWater.FilterDescendantsInstances = {{ terrain }}
local function probe(x, z)
	local s = workspace:Raycast(Vector3.new(x, 120, z), Vector3.new(0, -260, 0), solidOnly)
	local w = workspace:Raycast(Vector3.new(x, 120, z), Vector3.new(0, -260, 0), withWater)
	local water = nil
	if w and w.Material == Enum.Material.Water then
		water = w.Position.Y
	end
	return {{ solid = s and s.Position.Y or false, mat = s and s.Material.Name or false, water = water or false }}
end
local out = {{ fillMs = fillMs, items = #TerrainPlan.Build(Config), probes = {{}}, shore = {{}}, seams = {{}}, hills = {{}} }}
for _, p in POINTS do
	out.probes[p[1]] = probe(p[2], p[3])
end
for _, side in {{ -1, 1 }} do
	for d = {TERRAIN["Shore"] - 10:g}, {TERRAIN["Shore"] + 30:g}, 2 do
		local r = probe(BEACH_X, side * d)
		table.insert(out.shore, {{ side * d, r.solid, r.mat, r.water }})
	end
end
for _, seam in SEAMS do
	local row = {{}}
	for k = -12, 12 do
		local x = seam[1] + k * 0.5
		local r = probe(x, seam[2])
		table.insert(row, {{ x, r.mat }})
	end
	table.insert(out.seams, {{ seam[1], seam[2], row }})
end
local n, k = 0, 0
for _, item in TerrainPlan.Build(Config) do
	if item.Tag == "hill" then
		k += 1
	end
	if item.Tag == "hill" and k % 40 == 1 then -- um anel de cada morro, morros espalhados
		n += 1
		local r = probe(item.Center[1], item.Center[3])
		table.insert(out.hills, {{ item.Center[1], item.Center[3], r.solid, r.mat }})
	end
end
out.props = {{ Decoration = terrain.Decoration, WaterColor = tostring(terrain.WaterColor), WaterTransparency = terrain.WaterTransparency }}
return game:GetService("HttpService"):JSONEncode(out)
""")
    return "\n".join(lines)


def zone_floor(x):
    """Material do chão da zona que contém x (Config.Terrain.Zones), pelas divisas das zonas."""
    text = open(os.path.join(SHARED, "Config.luau"), encoding="utf-8").read()
    floors = re.findall(r'\{ Floor = "(\w+)"', re.search(r"\tZones = \{(.*?)\n\t\},", text, re.S).group(1))
    n = int((x - MAP["AvenueStartX"]) // MAP["ZoneLength"])
    return floors[n] if 0 <= n < len(floors) else None


def check(result):
    """Confere as medidas; devolve (linhas do relatório, número de falhas)."""
    lines, bad = [], 0
    expect = {name: kind for name, _, _, kind in probes()}

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHA ") + text)

    lines.append(f"TerrainBuilder.Init: {result['items']} blocos em {result['fillMs']:.0f} ms")
    row(result["fillMs"] < 1000, f"monta em menos de 1 s ({result['fillMs']:.0f} ms)")
    for name, kind in expect.items():
        p = result["probes"][name]
        solid, mat, water = p["solid"], p["mat"], p["water"]
        desc = f"{name}: sólido {solid if solid is False else round(solid, 3)} {mat}, água {water if water is False else round(water, 3)}"
        if kind == "water":
            ok = water is not False and WATER[0] <= water <= WATER[1] and solid is not False and solid < water
        elif kind == "dry" and mat in BUMPY:  # mancha ondulada (pedra, lava) longe da pista
            ok = solid is not False and abs(solid - TERRAIN["Top"]) <= BUMPY_RANGE and water is False
        else:
            ok = solid is not False and DRY[0] <= solid <= DRY[1] and water is False
            if kind == "pad":
                ok = ok and mat != "Grass" and mat not in BUMPY
        row(ok, desc)
    # beira da praia: areia seca no nível até a beira, depois água no nível com o fundo descendo
    shore = TERRAIN["Shore"]
    for z, solid, mat, water in result["shore"]:
        d = abs(z)
        if d <= shore - 4:
            ok = solid is not False and DRY[0] <= solid <= DRY[1] and water is False
        elif d >= shore + 2:
            ok = water is not False and WATER[0] <= water <= WATER[1] and solid is not False and solid < water
        else:
            ok = True  # a beira (de shore - 4 a shore + 2): o motor arredonda a quina
        row(ok, f"beira da praia z={z}: areia {solid if solid is False else round(solid, 2)} {mat}, água {water if water is False else round(water, 2)}")
    # divisas: onde o material passa a ser o da zona seguinte (3 de 4 linhas dentro de meio voxel da grade, seam_ok)
    by_x = {}
    for x, z, samples in result["seams"]:
        right = zone_floor(x + 1)
        first = next((sx for sx, mat in samples if mat == right and all(m == right for xx, m in samples if xx >= sx)), None)
        by_x.setdefault(x, []).append((z, right, first, None if first is None else first - x))
    for x, found in by_x.items():
        good = sum(1 for _, _, first, _ in found if seam_ok(first, x))
        detail = ", ".join(f"z={z}: {'?' if first is None else f'{first:g}'}" for z, _, first, _ in found)
        row(good >= len(found) - 1, f"divisa x={x}: {found[0][1]} começa em ({detail})")
    for x, z, solid, mat in result["hills"]:
        row(solid is not False and solid > TERRAIN["Top"] + 2, f"morro em ({x:.0f}, {z:.0f}): topo {solid if solid is False else round(solid, 2)} {mat}")
    row(result["props"]["Decoration"] is False, f"grama animada desligada (o xadrez cobre o chão); água {result['props']['WaterColor']}")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    state, results, error, logs = luau_exec.run(script)
    if state != "COMPLETE" or not results:
        print("tarefa:", state, json.dumps(error, ensure_ascii=False) if error else "")
        if logs:
            print(json.dumps(logs, ensure_ascii=False)[:4000])
        return 1
    result = json.loads(results[0])
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - 1 - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
