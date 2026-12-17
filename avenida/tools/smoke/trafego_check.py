#!/usr/bin/env python3
"""
Confere os semáforos e a placa de rua (Task 32: o atributo Traffic do StarterPlayerScripts/WorldLife e os modelos Semaforo e
PlacaRua) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/trafego_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/trafego_check.py --script   # só imprime o script Luau que seria enviado

Como o worldlife_check.py: o WorldLife.luau DE VERDADE num ModuleScript (o jogador local vira uma pasta falsa com o atributo
LowGfx e a câmera uma tabela), o Shared e o Game do repositório no lugar, o Models.Init de verdade carregando só o Semaforo e a
PlacaRua do Config.Models (os assets enviados) para o Models3D e o Swaps.Apply de verdade em cada âncora. A cena, longe do mapa:
os dois semáforos de uma faixa (fases 0 e 1, como o gerador põe, com os Pivot_/Axis_ das lâmpadas do builder/street.py), um
terceiro sem modelo (as lâmpadas em blocos) e uma placa de rua. Confere:
  1. os modelos chegam no Models3D e o Swaps junta as lâmpadas do Semaforo (Vermelho, Amarelo e Verde, de Neon) em Models com o
     nome delas;
  2. com a câmera perto, em cada amostra: uma lâmpada acesa só (o Neon da cor dela) e as outras apagadas (plástico com
     Traffic.Dim da cor), a da vez pelo WorldLifeRules.TrafficLamp no relógio do servidor (fora uns décimos de segundo da troca),
     as três cores aparecem, e os dois da faixa sempre em fases opostas; o sem modelo troca as peças em blocos;
  3. "gráficos baixos": continuam trocando;
  4. longe da câmera: param (nada é escrito) e, de volta, mostram a cor da vez;
  5. a placa de rua: o modelo entra, a placa em blocos fica transparente e o texto (SurfaceGui com o nome do jogo e o da rua)
     continua nela;
  6. nenhum erro nem aviso no LogService.
A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja luau_exec.py). Nunca imprima cabeçalhos.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import game_check  # noqa: E402
import luau_exec  # noqa: E402
import street  # noqa: E402
import worldlife_check  # noqa: E402


def spin_table():
    """As lâmpadas do street.SPIN como tabela Lua: { Vermelho = { p = Vector3, a = Vector3 }, ... }."""
    rows = []
    for label, (p, a) in street.SPIN["Semaforo"].items():
        rows.append(f"{label} = {{ p = Vector3.new({p[0]}, {p[1]}, {p[2]}), a = Vector3.new({a[0]}, {a[1]}, {a[2]}) }}")
    return "{ " + ", ".join(rows) + " }"


def build_script():
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_check.modules(game_check.GAME)),
        "local WORLDLIFE_SOURCE = " + game_check.long_string(worldlife_check.worldlife_source()),
        "local SPIN = " + spin_table(),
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

for _, name in { "Shared", "WorldLifeCheck", "Models3D" } do
	local old = ReplicatedStorage:FindFirstChild(name)
	if old then old:Destroy() end
end
for _, old in { ServerScriptService:FindFirstChild("Game"), Workspace:FindFirstChild("TrafegoTest"), Workspace:FindFirstChild("WorldLife") } do
	if old then old:Destroy() end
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
local holder = makeFolder(ReplicatedStorage, "WorldLifeCheck", { { "WorldLife", WORLDLIFE_SOURCE } })

local Config = require(Shared.Config)
local R = require(Shared.WorldLifeRules)
local T = Config.WorldLife.Traffic
out.dim = T.Dim
Config.Models = { Semaforo = Config.Models.Semaforo, PlacaRua = Config.Models.PlacaRua }
local okModels, errModels = pcall(require(GameFolder.Models).Init)
out.modelsInit = okModels and true or tostring(errModels)
local M3 = ReplicatedStorage:FindFirstChild("Models3D")
out.models = { Semaforo = M3 ~= nil and M3:FindFirstChild("Semaforo") ~= nil, PlacaRua = M3 ~= nil and M3:FindFirstChild("PlacaRua") ~= nil }
local Swaps = require(GameFolder.Swaps)

local fakePlayer = Instance.new("Folder")
fakePlayer.Name = "JogadorFalso"
local O = Vector3.new(-6000, 300, -6000) -- longe do mapa (o worldlife_check fica em +6000, +6000 e o mar_check em -6000, +6000)
local camera = { CFrame = CFrame.new(O + Vector3.new(0, 10, -40)) }
_G.WorldLifeTestPlayer = fakePlayer
_G.WorldLifeTestCamera = camera

local root = Instance.new("Folder")
root.Name = "TrafegoTest"
root.Parent = Workspace
local COLORS = { Vermelho = Color3.fromRGB(235, 52, 46), Amarelo = Color3.fromRGB(255, 190, 40), Verde = Color3.fromRGB(40, 220, 110) }
local function block(parent, name, cf, size, color, material, transparency)
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Anchored = true
	p.Color = color
	p.Material = material
	p.Transparency = transparency or 0
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Parent = parent
	return p
end
-- um semáforo como o props.traffic_light põe: a âncora (Model3D, Traffic, Pivot_/Axis_ das lâmpadas), a peça Anchor e as
-- lâmpadas em blocos; com o modelo, o Swaps.Apply de verdade
local function semaforo(name, at, side, phase, model)
	local m = Instance.new("Model")
	m.Name = name
	m:SetAttribute("Model3D", if model then "Semaforo" else "SemaforoSemModelo")
	m:SetAttribute("Traffic", phase)
	for label, s in SPIN do
		m:SetAttribute("Pivot_" .. label, s.p)
		m:SetAttribute("Axis_" .. label, s.a)
	end
	local base = CFrame.new(at) * CFrame.Angles(0, math.rad(90 * side), 0)
	block(m, "Anchor", base, Vector3.new(0.2, 0.2, 0.2), Color3.new(1, 1, 1), Enum.Material.SmoothPlastic, 1)
	for label, s in SPIN do
		block(m, label, base * CFrame.new(s.p) * CFrame.Angles(0, math.rad(90), 0), Vector3.new(0.15, 0.9, 0.9), COLORS[label], Enum.Material.Neon)
	end
	m.Parent = root
	if model and M3 and M3:FindFirstChild("Semaforo") then
		Swaps.Apply(m, M3.Semaforo)
	end
	return m
end
local lightA = semaforo("SemaforoA", O + Vector3.new(0, 0.3, 21.4), 1, 0, true)
local lightB = semaforo("SemaforoB", O + Vector3.new(15, 0.3, -21.4), -1, 1, true)
local lightC = semaforo("SemaforoC", O + Vector3.new(-15, 0.3, -21.4), -1, 0, false)

-- 1. o Swaps juntou as lâmpadas do modelo em Models com o nome delas
local groups = {}
for _, label in { "Vermelho", "Amarelo", "Verde" } do
	local clone = lightA:FindFirstChild("Model3D")
	local g = clone and clone:FindFirstChild(label)
	local neon = 0
	if g and g:IsA("Model") then
		for _, d in g:GetDescendants() do
			if d:IsA("BasePart") and d.Material == Enum.Material.Neon then
				neon += 1
			end
		end
	end
	groups[label] = neon
end
out.groups = groups

-- 5. a placa de rua: a placa em blocos com o texto (as duas linhas) e o Swaps de verdade
local sign = Instance.new("Model")
sign.Name = "PlacaTeste"
sign:SetAttribute("Model3D", "PlacaRua")
local signBase = CFrame.new(O + Vector3.new(-30, 0.3, 23.45))
block(sign, "Anchor", signBase, Vector3.new(0.2, 0.2, 0.2), Color3.new(1, 1, 1), Enum.Material.SmoothPlastic, 1)
local board = block(sign, "SignBoard", signBase * CFrame.new(0, 7.7, 0), Vector3.new(5, 1.8, 0.35), Color3.fromRGB(30, 80, 160), Enum.Material.SmoothPlastic)
local gui = Instance.new("SurfaceGui")
gui.Face = Enum.NormalId.Front
gui.Parent = board
for _, key in { "GAME_NAME", "STREET_PASTEL" } do
	local l = Instance.new("TextLabel")
	l.Text = key
	l:SetAttribute("TextKey", key)
	l.Parent = gui
end
sign.Parent = root
if M3 and M3:FindFirstChild("PlacaRua") then
	Swaps.Apply(sign, M3.PlacaRua)
end
local signClone = sign:FindFirstChild("Model3D")
local signParts = 0
for _, d in (signClone and signClone:GetDescendants() or {}) do
	if d:IsA("BasePart") then
		signParts += 1
	end
end
out.sign = { swapped = signClone ~= nil, parts = signParts, pivot = signClone ~= nil and signClone:FindFirstChild("Pivot", true) ~= nil,
	board = board.Transparency, gui = gui.Parent == board and gui.Enabled, labels = #gui:GetChildren() }

-- as lâmpadas de um semáforo: as do clone (os Models do Swaps) ou as em blocos
local function lampsOf(m)
	local out_ = {}
	local clone = m:FindFirstChild("Model3D")
	for _, label in { "Vermelho", "Amarelo", "Verde" } do
		local parts = {}
		local g = clone and clone:FindFirstChild(label)
		for _, d in (g and g:GetDescendants() or m:GetChildren()) do
			if d:IsA("BasePart") and (g ~= nil or d.Name == label) then
				table.insert(parts, d)
			end
		end
		out_[label] = parts
	end
	return out_
end
local lights = { A = { m = lightA, phase = 0 }, B = { m = lightB, phase = 1 }, C = { m = lightC, phase = 0 } }
for _, l in lights do
	l.lamps = lampsOf(l.m)
	l.colors = {}
	for label, parts in l.lamps do
		for _, p in parts do
			l.colors[p] = p.Color -- aceso, antes do WorldLife.Start (o Swaps pintou pelo nome; em blocos, a cor do gerador)
		end
	end
end
local wlOk, WorldLife = pcall(require, holder.WorldLife)
out.loaded = wlOk
if not wlOk then
	out.loadErr = tostring(WorldLife)
	return HttpService:JSONEncode(out)
end
local startOk, startErr = pcall(WorldLife.Start)
out.started = startOk
out.startErr = if startOk then nil else tostring(startErr)

-- a lâmpada acesa (nil se nenhuma, "+" se mais de uma) e se as apagadas estão no plástico escuro da cor delas
local function state(l)
	local lit, darkOk = nil, true
	for label, parts in l.lamps do
		local on = #parts > 0
		for _, p in parts do
			if p.Material ~= Enum.Material.Neon then
				on = false
				local c, want = p.Color, l.colors[p]
				if p.Material ~= Enum.Material.SmoothPlastic or math.abs(c.R - want.R * T.Dim) > 0.01 or math.abs(c.G - want.G * T.Dim) > 0.01
					or math.abs(c.B - want.B * T.Dim) > 0.01 then
					darkOk = false
				end
			end
		end
		if on then
			lit = if lit then "+" else label
		end
	end
	return lit, darkOk
end

local s = { samples = 0, wrong = 0, multi = 0, dark = true, seen = {}, opposite = 0, changes = { A = 0, B = 0, C = 0 } }
local last = {}
local function sample(tag, check)
	local now = Workspace:GetServerTimeNow()
	local got = {}
	for name, l in lights do
		local lit, darkOk = state(l)
		got[name] = lit
		if check then
			s.samples += 1
			s.dark = s.dark and darkOk
			if lit == "+" or lit == nil then
				s.multi += 1
			else
				s.seen[name .. lit] = true
				local want = { R.TrafficLamp(now, l.phase, T), R.TrafficLamp(now - 0.25, l.phase, T), R.TrafficLamp(now + 0.25, l.phase, T) }
				if lit ~= want[1] and lit ~= want[2] and lit ~= want[3] then
					s.wrong += 1
				end
			end
		end
		if last[name] ~= nil and last[name] ~= lit then
			s.changes[name] += 1
		end
		last[name] = lit
	end
	if check and got.A and got.B and got.A ~= "+" and got.B ~= "+" and (got.A == "Vermelho") == (got.B == "Vermelho") then
		-- fora uns décimos de segundo da troca, um anda e o outro para
		local now2 = Workspace:GetServerTimeNow()
		if (R.TrafficLamp(now2 - 0.25, 0, T) == R.TrafficLamp(now2 + 0.25, 0, T)) then
			s.opposite += 1
		end
	end
	return got
end

task.wait(0.3)
for _ = 1, 140 do -- 14 s: mais que um ciclo (12 s)
	sample("perto", true)
	task.wait(0.1)
end
out.near = { samples = s.samples, wrong = s.wrong, multi = s.multi, dark = s.dark, seen = s.seen, opposite = s.opposite,
	changes = table.clone(s.changes) }

-- 3. gráficos baixos: continuam trocando
fakePlayer:SetAttribute("LowGfx", true)
sample("low", false)
for k in s.changes do
	s.changes[k] = 0
end
for _ = 1, 70 do
	sample("low", false)
	task.wait(0.1)
end
out.lowChanges = table.clone(s.changes)
fakePlayer:SetAttribute("LowGfx", false)

-- 4. longe: param; de volta, a cor da vez
camera.CFrame = CFrame.new(O + Vector3.new(4000, 10, 0))
task.wait(0.3)
sample("longe", false) -- a base (uma troca de antes de a câmera sair não conta)
for k in s.changes do
	s.changes[k] = 0
end
for _ = 1, 70 do
	sample("longe", false)
	task.wait(0.1)
end
out.farChanges = table.clone(s.changes)
camera.CFrame = CFrame.new(O + Vector3.new(0, 10, -40))
task.wait(0.4)
local back = sample("volta", false)
local now = Workspace:GetServerTimeNow()
out.back = { A = back.A == R.TrafficLamp(now, 0, T) or back.A == R.TrafficLamp(now - 0.4, 0, T),
	B = back.B == R.TrafficLamp(now, 1, T) or back.B == R.TrafficLamp(now - 0.4, 1, T) }

task.wait(0.2)
logConn:Disconnect()
root:Destroy()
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

    row(out.get("modelsInit") is True and all(out.get("models", {}).values()),
        f"Models.Init carrega o Semaforo e a PlacaRua no Models3D ({out.get('models')}, {out.get('modelsInit')})")
    row(all(out.get("groups", {}).get(k, 0) >= 1 for k in ("Vermelho", "Amarelo", "Verde")),
        f"o Swaps junta as lâmpadas do modelo em Models Vermelho, Amarelo e Verde, de Neon ({out.get('groups')})")
    sg = out.get("sign", {})
    row(sg.get("swapped") and sg.get("parts", 0) >= 3 and not sg.get("pivot") and sg.get("board") == 1 and sg.get("gui")
        and sg.get("labels") == 2,
        f"a placa de rua troca pelo modelo e o texto continua na placa em blocos, transparente ({sg})")
    row(out.get("loaded"), "o WorldLife.luau carrega" + ("" if out.get("loaded") else f": {out.get('loadErr')}"))
    if not out.get("loaded"):
        return failures
    row(out.get("started"), "WorldLife.Start sem erro" + ("" if out.get("started") else f": {out.get('startErr')}"))
    n = out["near"]
    row(n["samples"] >= 300 and n["multi"] == 0,
        f"uma lâmpada acesa por vez em cada semáforo ({n['samples']} amostras, {n['multi']} com nenhuma ou mais de uma)")
    row(n["wrong"] == 0, f"a da vez pelo WorldLifeRules.TrafficLamp no relógio do servidor ({n['wrong']} fora da hora)")
    seen = n["seen"]
    row(all(seen.get(k + c) for k in ("A", "B", "C") for c in ("Vermelho", "Amarelo", "Verde")),
        f"as três cores aparecem nos três semáforos em 14 s ({sorted(seen)})")
    row(n["opposite"] == 0, f"os dois da faixa em fases opostas (um anda, o outro para; {n['opposite']} amostras juntos)")
    row(n["dark"], f"apagada, a lâmpada vira plástico com Dim ({out.get('dim')}) da cor dela")
    row(n["changes"]["C"] >= 3, f"o semáforo sem modelo troca as peças em blocos ({n['changes']['C']} trocas em 14 s)")
    lc = out["lowChanges"]
    row(all(v >= 1 for v in lc.values()), f"gráficos baixos: continuam trocando ({lc} trocas em 7 s)")
    fc = out["farChanges"]
    row(all(v == 0 for v in fc.values()) and all(out["back"].values()),
        f"longe da câmera param ({fc} trocas em 7 s) e, de volta, mostram a cor da vez ({out['back']})")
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
