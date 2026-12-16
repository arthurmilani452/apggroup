#!/usr/bin/env python3
"""
Confere o sistema Swaps (troca da versão em blocos pelo modelo 3D) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/swaps_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/swaps_check.py --script   # só imprime o script Luau que seria enviado

O script enviado troca ReplicatedStorage.Shared e ServerScriptService.Game pelos ModuleScripts do repositório (como o
game_check.py), cria modelos de teste em Models3D e âncoras de teste no Workspace, roda o Swaps.Init de verdade e confere:
  1. âncora A (escala 2, girada 90 graus): o clone entra em (10, 2, 20) com 4 x 4 x 4, sem colisão nem consulta; a peça
     em blocos some (Transparency 1); a Hitbox continua colidindo; Swapped = true;
  2. chega atrasado: o modelo da âncora B entra em Models3D 0,5 s depois do Init e B troca em até 2 s;
  3. sem modelo: a âncora C fica igual (peça visível, sem Swapped);
  4. sem Pivot: o fundo da caixa fica no chão da âncora;
  5. cor por âncora: a âncora E (atributo Color_Body) repinta Body_FF0000 e deixa Trim_0000FF como está; a A (sem o atributo)
     fica com a cor do modelo;
  6. transparência por âncora (o vidro dos interiores): a âncora E (atributo Alpha_Trim = 0,6) deixa Trim_0000FF com
     Transparency 0,6 e o Body opaco; a A (sem o atributo) fica opaca;
  7. nenhum erro nem aviso no LogService.
A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja luau_exec.py). Nunca imprima cabeçalhos.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import luau_exec  # noqa: E402


def build_script():
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_check.modules(game_check.GAME)),
        """
local HttpService = game:GetService("HttpService")
local LogService = game:GetService("LogService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")
local out = { logs = {} }

local logConn = LogService.MessageOut:Connect(function(message, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then
		table.insert(out.logs, string.sub(message, 1, 300))
	end
end)

for _, old in { ReplicatedStorage:FindFirstChild("Shared"), ServerScriptService:FindFirstChild("Game"), ReplicatedStorage:FindFirstChild("Models3D"), Workspace:FindFirstChild("SwapsTest") } do
	old:Destroy()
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
makeFolder(ReplicatedStorage, "Shared", SHARED_SOURCES)
local GameFolder = makeFolder(ServerScriptService, "Game", GAME_SOURCES)

local function newPart(parent, name, size, cf)
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Anchored = true
	p.Parent = parent
	return p
end

local models = Instance.new("Folder")
models.Name = "Models3D"
models.Parent = ReplicatedStorage

-- modelo com Pivot na origem e um corpo 2 x 2 x 2 com o centro em (0, 1, 0)
local function withPivot(name)
	local m = Instance.new("Model")
	m.Name = name
	newPart(m, "Body_FF0000", Vector3.new(2, 2, 2), CFrame.new(0, 1, 0)).Color = Color3.fromRGB(255, 0, 0) -- o Models pinta pelo nome
	local pivot = newPart(m, "Pivot", Vector3.new(0.2, 0.2, 0.2), CFrame.new(0, 0, 0))
	pivot.Transparency = 1
	local script = Instance.new("Script")
	script.Name = "Vindo"
	script.Parent = m
	return m
end
withPivot("TesteSwap").Parent = models
local colored = withPivot("TesteCor")
newPart(colored, "Trim_0000FF", Vector3.new(1, 1, 1), CFrame.new(0, 3, 0)).Color = Color3.fromRGB(0, 0, 255)
colored.Parent = models
local noPivot = Instance.new("Model")
noPivot.Name = "SemPivot"
newPart(noPivot, "Body_00FF00", Vector3.new(2, 2, 2), CFrame.new(0, 3, 0))
noPivot.Parent = models

local root = Instance.new("Folder")
root.Name = "SwapsTest"
root.Parent = Workspace
local function newAnchor(name, model3d, scale, cf)
	local m = Instance.new("Model")
	m.Name = name
	m:SetAttribute("Model3D", model3d)
	if scale then
		m:SetAttribute("Model3DScale", scale)
	end
	local a = newPart(m, "Anchor", Vector3.new(0.2, 0.2, 0.2), cf)
	a.Transparency = 1
	a.CanCollide = false
	newPart(m, "Block", Vector3.new(3, 3, 3), cf * CFrame.new(0, 1.5, 0))
	newPart(m, "Hitbox", Vector3.new(3, 3, 3), cf * CFrame.new(0, 1.5, 0)).Transparency = 1
	m.Parent = root
	return m
end
local A = newAnchor("A", "TesteSwap", 2, CFrame.new(10, 0, 20) * CFrame.Angles(0, math.rad(90), 0))
local B = newAnchor("B", "TesteTarde", nil, CFrame.new(30, 0, 20))
local C = newAnchor("C", "NaoExiste", nil, CFrame.new(50, 0, 20))
local D = newAnchor("D", "SemPivot", nil, CFrame.new(70, 0, 20))
local E = newAnchor("E", "TesteCor", nil, CFrame.new(90, 0, 20))
E:SetAttribute("Color_Body", Color3.fromRGB(10, 200, 30))
E:SetAttribute("Color_Outro", Color3.fromRGB(1, 2, 3)) -- rótulo que o modelo não tem: nada acontece
E:SetAttribute("Alpha_Trim", 0.6)
E:SetAttribute("Alpha_Outro", 0.3) -- rótulo que o modelo não tem: nada acontece

local Swaps = require(GameFolder.Swaps)
local t0 = os.clock()
local okInit, errInit = pcall(Swaps.Init)
out.init = { ok = okInit, err = if okInit then false else tostring(errInit), seconds = os.clock() - t0 }

local function v3(v) return { v.X, v.Y, v.Z } end

-- A
local a3d = A:FindFirstChild("Model3D")
out.a = { swapped = A:GetAttribute("Swapped") == true, has3D = a3d ~= nil }
if a3d then
	local body = a3d:FindFirstChild("Body_FF0000")
	out.a.body = body ~= nil
	if body then
		out.a.pos = v3(body.Position)
		out.a.size = v3(body.Size)
		out.a.collide, out.a.query, out.a.touch, out.a.anchored = body.CanCollide, body.CanQuery, body.CanTouch, body.Anchored
	end
	out.a.pivotGone = a3d:FindFirstChild("Pivot") == nil
	local scripts = 0
	for _, d in a3d:GetDescendants() do
		if d:IsA("LuaSourceContainer") then scripts += 1 end
	end
	out.a.scripts = scripts
end
out.a.blockTransparency = A.Block.Transparency
out.a.blockShadow = A.Block.CastShadow
out.a.hitboxCollide = A.Hitbox.CanCollide
out.a.hitboxTransparency = A.Hitbox.Transparency
out.a.anchorTransparency = A.Anchor.Transparency

-- B chega atrasado
out.b = { before = B:GetAttribute("Swapped") == true }
task.delay(0.5, function()
	withPivot("TesteTarde").Parent = models
end)
local waited = 0
while waited < 2 and B:GetAttribute("Swapped") ~= true do
	task.wait(0.1)
	waited += 0.1
end
out.b.after = B:GetAttribute("Swapped") == true
out.b.has3D = B:FindFirstChild("Model3D") ~= nil
out.b.blockTransparency = B.Block.Transparency
out.b.seconds = waited

-- C sem modelo
out.c = { swapped = C:GetAttribute("Swapped"), has3D = C:FindFirstChild("Model3D") ~= nil, blockTransparency = C.Block.Transparency }

-- D sem Pivot
local d3d = D:FindFirstChild("Model3D")
out.d = { has3D = d3d ~= nil }
if d3d then
	local body = d3d:FindFirstChild("Body_00FF00")
	out.d.pos = v3(body.Position)
	out.d.bottom = body.Position.Y - body.Size.Y / 2
end

-- E: cor por âncora
local e3d = E:FindFirstChild("Model3D")
out.e = { has3D = e3d ~= nil }
local function rgb(c) return { math.round(c.R * 255), math.round(c.G * 255), math.round(c.B * 255) } end
if e3d then
	out.e.body = rgb(e3d:FindFirstChild("Body_FF0000").Color)
	out.e.trim = rgb(e3d:FindFirstChild("Trim_0000FF").Color)
	out.e.trimAlpha = e3d:FindFirstChild("Trim_0000FF").Transparency
	out.e.bodyAlpha = e3d:FindFirstChild("Body_FF0000").Transparency
end
out.a.bodyAlpha = a3d and a3d:FindFirstChild("Body_FF0000").Transparency or false
out.a.bodyColor = a3d and rgb(a3d:FindFirstChild("Body_FF0000").Color) or false

task.wait(0.5)
logConn:Disconnect()
root:Destroy()
models:Destroy()
return HttpService:JSONEncode(out)
""",
    ])


def check(out):
    failures = 0

    def row(ok, text):
        nonlocal failures
        if not ok:
            failures += 1
        print(("OK   " if ok else "FALHA ") + text)

    def near(a, b, tol=0.01):
        return all(abs(x - y) <= tol for x, y in zip(a, b))

    fmt = lambda v: "(" + ", ".join(f"{x:.2f}" for x in v) + ")"  # noqa: E731
    row(out["init"]["ok"], "Swaps.Init sem erro" + ("" if out["init"]["ok"] else f": {out['init']['err']}"))
    row(out["init"]["seconds"] < 0.5, f"Swaps.Init não bloqueia ({out['init']['seconds']:.3f} s)")

    a = out["a"]
    row(a["swapped"] and a["has3D"], "A: trocada (Swapped, filho Model3D)")
    if a.get("body"):
        row(near(a["pos"], (10, 2, 20)), f"A: corpo em {fmt(a['pos'])} (esperado (10.00, 2.00, 20.00))")
        row(near(a["size"], (4, 4, 4)), f"A: corpo com {fmt(a['size'])} (escala 2: 4 x 4 x 4)")
        row(not a["collide"] and not a["query"] and not a["touch"] and a["anchored"], "A: corpo ancorado, sem colisão, toque nem consulta")
    else:
        row(False, "A: sem o corpo Body_FF0000 no clone")
    row(a.get("pivotGone", False), "A: a peça Pivot foi apagada")
    row(a.get("scripts", 1) == 0, "A: sem scripts no clone")
    row(a["blockTransparency"] == 1 and a["blockShadow"] is False, "A: peça em blocos escondida (Transparency 1, sem sombra)")
    row(a["hitboxCollide"] and a["hitboxTransparency"] == 1, "A: Hitbox continua colidindo e invisível")
    row(a["anchorTransparency"] == 1, "A: Anchor continua fantasma")

    b = out["b"]
    row(not b["before"], "B: ainda em blocos logo depois do Init (modelo ainda não chegou)")
    row(b["after"] and b["has3D"] and b["blockTransparency"] == 1, f"B: chega atrasado e troca ({b['seconds']:.1f} s depois do Init)")

    c = out["c"]
    row(c.get("swapped") is None and not c["has3D"] and c["blockTransparency"] == 0, "C: sem modelo, fica igual (Block visível, sem Swapped)")

    d = out["d"]
    row(d["has3D"] and abs(d.get("bottom", 99)) < 0.01, f"D: sem Pivot, o fundo da caixa no chão (fundo y = {d.get('bottom', float('nan')):.2f})")

    e = out["e"]
    row(e["has3D"] and e.get("body") == [10, 200, 30], f"E: Color_Body pinta Body_FF0000 de verde ({e.get('body')})")
    row(e["has3D"] and e.get("trim") == [0, 0, 255], f"E: Trim_0000FF fica como está ({e.get('trim')})")
    row(a.get("bodyColor") == [255, 0, 0], f"A: sem Color_ a cor do modelo continua ({a.get('bodyColor')})")
    row(e["has3D"] and abs(e.get("trimAlpha", -1) - 0.6) < 1e-3, f"E: Alpha_Trim deixa Trim_0000FF transparente ({e.get('trimAlpha')})")
    row(e["has3D"] and e.get("bodyAlpha") == 0, f"E: o Body (sem Alpha_) fica opaco ({e.get('bodyAlpha')})")
    row(a.get("bodyAlpha") == 0, f"A: sem Alpha_ o modelo fica opaco ({a.get('bodyAlpha')})")

    row(not out["logs"], "nenhum erro nem aviso no LogService" + ("" if not out["logs"] else ": " + " | ".join(out["logs"][:3])))
    return failures


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return
    state, results, error, _logs = luau_exec.run(script, timeout="120s", wait=180)
    if state != "COMPLETE":
        print(f"FALHA tarefa {state}: {error}")
        sys.exit(1)
    failures = check(json.loads(results[0]))
    print(f"\n{failures} falha(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
