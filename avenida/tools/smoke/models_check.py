#!/usr/bin/env python3
"""
Confere os modelos 3D do Blender (Config.Models) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/models_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/models_check.py --script   # só imprime o script Luau que seria enviado

O script enviado troca ReplicatedStorage.Shared e ServerScriptService.Game pelos ModuleScripts do repositório (como o
game_check.py) e, para cada nome de Config.Models com ID:
  1. carrega o asset cru (InsertService:LoadAsset) e mede a caixa: tem de ter o tamanho e os eixos do Blender
     (avenida/art/blender/out/models.json), senão o modelo entra deitado ou virado no jogo; os modelos do mapa
     ("pivot": true no models.json) têm de ter a peça Pivot (a origem que o Swaps usa), com o centro da caixa no frame
     dela igual ao do Blender (no pé e sem o giro de 180 graus do importador), e um ID no Config.Models;
  2. roda o Models.Init de verdade e confere Models3D: todo modelo chegou, sem scripts, cada MeshPart pintada com a cor
     do nome, ou a da neve durante o Natal (e o material, quando o nome tem um), e os que trocam peça do terreno (Cofre, Malote) com o maior
     lado igual ao da peça (ModelNames.FitSizes);
  3. monta cada arma com o WeaponBuilder: o modelo 3D entra (Model3D), com o maior lado do tamanho da arma e as peças
     feitas por código escondidas.
A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja luau_exec.py). Nunca imprima cabeçalhos.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import luau_exec  # noqa: E402

BLENDER = os.path.join(AVENIDA, "art", "blender", "out", "models.json")
TOLERANCE = 0.05  # 5% no tamanho de cada eixo
PIVOT_TOLERANCE = 0.01  # centro do modelo do mapa no frame da Pivot: 1% do lado
WEAPONS = ("Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola")


def blender_rows():
    with open(BLENDER, encoding="utf-8") as f:
        return json.load(f)


def blender_sizes():
    return {m["name"]: m["size"] for m in blender_rows()}


def blender_centers():
    return {m["name"]: m.get("center", [0, 0, 0]) for m in blender_rows()}


def blender_pivots():
    """Os modelos do mapa: os que o Blender marcou com "pivot": true (peça Pivot na origem)."""
    return sorted(m["name"] for m in blender_rows() if m.get("pivot"))


def blender_part_centers():
    return {m["name"]: m["part_centers"] for m in blender_rows() if m.get("part_centers")}


def part_vectors(centers):
    """{peça: vetor até a primeira peça (em ordem alfabética)}: não depende da origem do asset."""
    names = sorted(centers)
    ref = centers[names[0]]
    return {n: [a - b for a, b in zip(centers[n], ref)] for n in names[1:]}


def build_script():
    weapons = ", ".join(json.dumps(w) for w in WEAPONS)
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_check.modules(game_check.GAME)),
        f"""
local HttpService = game:GetService("HttpService")
local InsertService = game:GetService("InsertService")
local LogService = game:GetService("LogService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local ServerStorage = game:GetService("ServerStorage")
local WEAPONS = {{ {weapons} }}
local out = {{ raw = {{}}, prepared = {{}}, weapons = {{}}, logs = {{}} }}

local logConn = LogService.MessageOut:Connect(function(message, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then
		table.insert(out.logs, string.sub(message, 1, 300))
	end
end)

for _, old in {{ {{ ReplicatedStorage, "Shared" }}, {{ ServerScriptService, "Game" }}, {{ ReplicatedStorage, "Models3D" }}, {{ ServerStorage, "Models3D" }} }} do
	local there = old[1]:FindFirstChild(old[2])
	if there then there:Destroy() end
end
local function makeFolder(parent, name, list)
	local folder = Instance.new("Folder")
	folder.Name = name
	for _, item in list do
		local m = Instance.new("ModuleScript")
		m.Name = item[1]
		m.Source = item[2]
		m.Parent = folder
	end
	folder.Parent = parent
	return folder
end
local Shared = makeFolder(ReplicatedStorage, "Shared", SHARED_SOURCES)
local GameFolder = makeFolder(ServerScriptService, "Game", GAME_SOURCES)
local Config = require(Shared.Config)
local ModelNames = require(Shared.ModelNames)

local function v3(v) return {{ v.X, v.Y, v.Z }} end

-- 1) o asset cru: a caixa no espaço do pivô (o pivô de um asset novo é o centro, sem giro)
-- (oito de cada vez: uma por uma, as centenas de peças não cabem no tempo que o Roblox dá)
local queue, busy = {{}}, 8
for name, id in Config.Models do
	table.insert(queue, {{ name, id }})
end
local function measure(name, id)
	if type(id) == "number" and id > 0 then
		local ok, res = pcall(InsertService.LoadAsset, InsertService, id)
		if not ok then
			out.raw[name] = {{ err = tostring(res) }}
		else
			local inner = res
			local kids = res:GetChildren()
			if #kids == 1 and kids[1]:IsA("Model") then inner = kids[1] end
			local box, size = inner:GetBoundingBox()
			local rx, ry, rz = box:ToEulerAnglesXYZ()
			local pivot = inner:FindFirstChild("Pivot", true)
			local hasPivot = pivot ~= nil and pivot:IsA("BasePart")
			out.raw[name] = {{
				size = v3(size), rot = {{ math.deg(rx), math.deg(ry), math.deg(rz) }}, pivot = hasPivot,
				-- o centro da caixa no frame da Pivot (a origem que o Swaps usa): tem de ser o center do Blender
				centerInPivot = if hasPivot then v3(pivot.CFrame:PointToObjectSpace(box.Position)) else nil,
			}}
			local centers = {{}}
			for _, d in inner:GetDescendants() do
				if d:IsA("BasePart") and centers[d.Name] == nil then
					centers[d.Name] = v3(d.Position)
				end
			end
			out.raw[name].partCenters = centers
			res:Destroy()
		end
	end
end
for _ = 1, busy do
	task.spawn(function()
		while #queue > 0 do
			local item = table.remove(queue)
			local ok, err = pcall(measure, item[1], item[2])
			if not ok then out.raw[item[1]] = {{ err = tostring(err) }} end
		end
		busy -= 1
	end)
end
while busy > 0 do task.wait(0.1) end

-- 2) o Models.Init de verdade
local Models = require(GameFolder.Models)
local NatalRules = require(Shared.NatalRules)
-- as peças da festa da praça que ainda não chegou dormem: o jogo só as carrega no mês delas (Shared/PlazaMonthRules)
local asleep = require(ReplicatedStorage.Shared.PlazaMonthRules).Asleep(Config.PlazaMonth, Config.Natal, require(ReplicatedStorage.Shared.Costume).Pieces, os.time())
local okInit, errInit = pcall(Models.Init)
out.init = {{ ok = okInit, err = if okInit then false else tostring(errInit) }}
local shared, server = ReplicatedStorage:FindFirstChild("Models3D"), ServerStorage:FindFirstChild("Models3D")
local sizes = ModelNames.FitSizes(Config)
for name, id in Config.Models do
	if type(id) == "number" and id > 0 then
		local hidden = ModelNames.ServerOnly(name) -- as esteiras e as máquinas ficam só no servidor
		local folder = if hidden then server else shared
		local model = folder and folder:FindFirstChild(name)
		local row = {{ asleep = asleep[name] == true or ModelNames.Redone(Config.Models, name), present = model ~= nil, leaked = hidden and shared ~= nil and shared:FindFirstChild(name) ~= nil }}
		if model then
			row.class = model.ClassName
			row.parts, row.wrong, row.scripts = 0, {{}}, 0
			for _, d in model:GetDescendants() do
				if d:IsA("BasePart") and d.Name ~= "Pivot" then -- a Pivot não tem cor: o Swaps apaga ela no clone
					row.parts += 1
					local hex, material = ModelNames.Parse(d.Name)
					if hex and Models.Natal() then -- no Natal, a neve do NatalRules nas folhas e nos telhados
						local label = string.match(d.Name, "^(.-)_%x%x%x%x%x%x") or ""
						hex = string.upper(NatalRules.SnowColor(name, label, hex) or hex)
					end
					if not hex then
						table.insert(row.wrong, d.Name .. ": nome sem cor")
					elseif string.upper(d.Color:ToHex()) ~= hex then
						table.insert(row.wrong, d.Name .. ": cor " .. d.Color:ToHex())
					elseif material and d.Material.Name ~= material then
						table.insert(row.wrong, d.Name .. ": material " .. d.Material.Name)
					end
				elseif d:IsA("LuaSourceContainer") then
					row.scripts += 1
				end
			end
			if model:IsA("Model") then
				local _, size = model:GetBoundingBox()
				row.longest = math.max(size.X, size.Y, size.Z)
			end
			row.target = sizes[name] or false
		end
		out.prepared[name] = row
	end
end

-- 3) as armas montadas
local WeaponBuilder = require(Shared.WeaponBuilder)
for _, id in WEAPONS do
	local ok, model = pcall(WeaponBuilder.Weapon, id)
	local row = {{ ok = ok }}
	if not ok then
		row.err = tostring(model)
	else
		local m3d = model:FindFirstChild("Model3D", true)
		row.has3D = m3d ~= nil
		if m3d then
			local _, size = m3d:GetBoundingBox()
			row.longest = math.max(size.X, size.Y, size.Z)
		end
		row.visibleCode = 0
		for _, d in model:GetChildren() do
			if d:IsA("BasePart") and d.Transparency < 1 then
				row.visibleCode += 1
			end
		end
		model:Destroy()
	end
	out.weapons[id] = row
end

task.wait(0.5)
logConn:Disconnect()
return HttpService:JSONEncode(out)
""",
    ])


def weapon_lengths():
    """O LENGTH de cada arma, lido do WeaponBuilder.luau."""
    import re
    text = game_check.read(os.path.join(game_check.SHARED, "WeaponBuilder.luau"))
    block = re.search(r"local LENGTH: \{ \[string\]: number \} = \{([^}]*)\}", text)
    return {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)", block.group(1))}


def got_parts_for(got, want):
    return {n: got[n] for n in want}


def check(out):
    failures = 0
    expected = blender_sizes()
    pivots = blender_pivots()
    centers = blender_centers()
    part_centers = blender_part_centers()
    lengths = weapon_lengths()

    def row(ok, text):
        nonlocal failures
        if not ok:
            failures += 1
        print(("OK   " if ok else "FALHA ") + text)

    row(out["init"]["ok"], "Models.Init sem erro" + ("" if out["init"]["ok"] else f": {out['init']['err']}"))
    for name in sorted(out["raw"]):
        raw = out["raw"][name]
        if raw.get("err"):
            row(False, f"{name}: LoadAsset falhou: {raw['err']}")
            continue
        want = expected.get(name)
        got = raw["size"]
        rot_ok = all(abs(a) < 0.5 for a in raw["rot"])
        if want is None:
            row(False, f"{name}: não está no models.json")
            continue
        axes_ok = all(abs(g - w) <= TOLERANCE * max(w, 0.05) for g, w in zip(got, want))
        fmt = lambda v: "(" + ", ".join(f"{x:.2f}" for x in v) + ")"  # noqa: E731
        row(axes_ok and rot_ok, f"{name}: asset {fmt(got)} x Blender {fmt(want)}" + ("" if rot_ok else f" girado {fmt(raw['rot'])}"))
        if name in pivots:
            # 1% do lado (e não os 5% do tamanho): um giro de 180 graus no eixo vertical tem de aparecer
            got_c = raw.get("centerInPivot")
            want_c = centers[name]
            c_ok = bool(raw.get("pivot")) and got_c is not None and all(
                abs(g - w) <= max(0.05, PIVOT_TOLERANCE * s) for g, w, s in zip(got_c, want_c, want))
            row(c_ok, f"{name}: peça Pivot no asset, no pé e sem giro (centro {fmt(got_c) if got_c else '-'}"
                f" no frame da Pivot; Blender {fmt(want_c)})")
        want_parts = part_centers.get(name)
        if want_parts:
            # o vetor de cada peça até a primeira, no asset cru: um giro de 180 graus no eixo vertical troca o sinal de
            # x e z deles (a origem do asset não importa). 2% do maior lado + 0,02
            tol = 0.02 * max(want) + 0.02
            got_parts = raw.get("partCenters") or {}
            missing = [p for p in want_parts if p not in got_parts]
            bad = []
            if not missing:
                got_v, want_v = part_vectors(got_parts_for(got_parts, want_parts)), part_vectors(want_parts)
                bad = [p for p, v in want_v.items() if any(abs(g - w) > tol for g, w in zip(got_v[p], v))]
            row(not missing and not bad, f"{name}: centros das peças no asset, como desenhado ({len(want_parts)} peças)"
                + (f"; sem a peça {missing[:3]}" if missing else "") + (f"; fora do lugar {bad[:3]}" if bad else ""))
    for name in pivots:
        if name not in out["raw"]:
            row(False, f"{name}: sem ID no Config.Models (modelo do mapa não enviado)")
    for name in sorted(out["prepared"]):
        p = out["prepared"][name]
        if p.get("asleep"):
            row(not p["present"], f"{name}: dorme até o mês da festa dela")
            continue
        if not p["present"]:
            row(False, f"{name}: não chegou em Models3D")
            continue
        elif p.get("leaked"):
            row(False, f"{name}: devia ficar só no servidor e foi para a tela de todo mundo")
            continue
        row(p["scripts"] == 0, f"{name}: sem scripts ({p['scripts']})")
        row(not p["wrong"], f"{name}: {p['parts']} peças pintadas pelo nome" + ("" if not p["wrong"] else ": " + "; ".join(p["wrong"][:4])))
        if p.get("target"):
            ok = abs(p["longest"] - p["target"]) <= TOLERANCE * p["target"]
            row(ok, f"{name}: maior lado {p['longest']:.2f} (peça {p['target']:.2f})")
    for wid in sorted(out["weapons"]):
        w = out["weapons"][wid]
        if not w["ok"]:
            row(False, f"arma {wid}: WeaponBuilder falhou: {w['err']}")
            continue
        row(w["has3D"], f"arma {wid}: modelo 3D na mão")
        if w["has3D"]:
            want = lengths.get(wid, 0)
            row(abs(w["longest"] - want) <= TOLERANCE * want, f"arma {wid}: maior lado {w['longest']:.2f} (LENGTH {want:.2f})")
        row(w["visibleCode"] == 0, f"arma {wid}: peças de código escondidas ({w['visibleCode']} visíveis)")
    model_logs = [line for line in out["logs"] if "[Models]" in line]
    row(not model_logs, "nenhum aviso do [Models]" + ("" if not model_logs else ": " + " | ".join(model_logs[:3])))
    for line in out["logs"]:
        if "[Models]" not in line:
            print("info  log: " + line)
    return failures


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return
    state, results, error, _logs = luau_exec.run(script, timeout="240s", wait=300)
    if state != "COMPLETE":
        print(f"FALHA tarefa {state}: {error}")
        sys.exit(1)
    failures = check(json.loads(results[0]))
    print(f"\n{failures} falha(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
