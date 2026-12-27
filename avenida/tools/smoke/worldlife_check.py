#!/usr/bin/env python3
"""
Confere a Vida no mapa (StarterPlayerScripts/WorldLife, Task 24) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/worldlife_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/worldlife_check.py --script   # só imprime o script Luau que seria enviado

O WorldLife é da tela de cada jogador e a sessão não tem cliente: o script enviado carrega o WorldLife.luau DE VERDADE num
ModuleScript, trocando só duas linhas do texto (o jogador local vira uma pasta falsa com o atributo LowGfx e a câmera vira uma
tabela com o CFrame), põe o Shared e o Game do repositório no lugar (o Swaps monta as peças que se mexem como no jogo), monta
uma cena de teste longe do mapa e chama o WorldLife.Start(). O laço roda no Heartbeat da sessão. Confere:
  1. chafariz: cada Attachment Jato vira as gotas (ParticleEmitter ligado, pela direita do Attachment, na velocidade da boca)
     e, nos estilos com Beam, o fio d'água com a curva do arco (CurveSize0/1 do WorldLifeRules.JetCurve, o eixo do Attachment na
     direção da água e o fim onde a água cai); estilo desconhecido fica de fora;
  2. gaivotas: as 3 do ponto voam (Workspace.WorldLife, 8 peças cada, sem colisão nem consulta), andam e ficam em volta do ponto;
  3. neon: o letreiro (modelo e em blocos) pisca: o Neon vira plástico escuro e volta; longe da câmera fica aceso;
  4. balanço: o varal inteiro gira em volta da corda (o X da âncora) sem sair do lugar; as bandeirinhas (Flag do Swaps) giram em
     volta do eixo delas;
  5. barco: sobe e desce até 0,15 e inclina de leve;
  6. giro: a roda gira em volta do eixo; o item da vitrine transparente para; tirado do mapa e posto de volta, gira de novo;
  7. relógio: os ponteiros na hora do DayCycle (o das horas e o dos minutos);
  8. máquina de dinheiro como o PlotBuilder monta (sem Swaps, sem Anchor, chega depois do Start): o Rolo gira (Spin "Rolo:40") e
     a Nota sai pelo eixo dela (Print "Nota:1.2"), com os brilhos;
  9. "gráficos baixos" (LowGfx): metade dos jatos e das gaivotas;
 10. nenhum erro nem aviso no LogService.
A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja luau_exec.py). Nunca imprima cabeçalhos.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import luau_exec  # noqa: E402

WORLDLIFE = os.path.join(game_check.SRC, "StarterPlayer", "StarterPlayerScripts", "WorldLife.luau")
SWAP = [
    ("local player = Players.LocalPlayer", "local player = Players.LocalPlayer or _G.WorldLifeTestPlayer"),
    ("local camera = Workspace.CurrentCamera", "local camera = _G.WorldLifeTestCamera or Workspace.CurrentCamera"),
]


def worldlife_source():
    src = game_check.read(WORLDLIFE)
    for old, new in SWAP:
        if src.count(old) != 1:
            raise SystemExit(f"WorldLife.luau: '{old}' não achado uma vez só (atualize o worldlife_check.py)")
        src = src.replace(old, new)
    return src


def build_script():
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_check.modules(game_check.GAME)),
        "local WORLDLIFE_SOURCE = " + game_check.long_string(worldlife_source()),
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

for _, name in { "Shared", "WorldLifeCheck" } do
	local old = ReplicatedStorage:FindFirstChild(name)
	if old then old:Destroy() end
end
for _, old in { ServerScriptService:FindFirstChild("Game"), Workspace:FindFirstChild("WorldLifeTest"), Workspace:FindFirstChild("WorldLife") } do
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
local DayCycle = require(Shared.DayCycle)
local Swaps = require(GameFolder.Swaps)
local W = Config.WorldLife

-- o jogador local e a câmera de mentira (a sessão não tem cliente)
local fakePlayer = Instance.new("Folder")
fakePlayer.Name = "JogadorFalso"
local O = Vector3.new(6000, 300, 6000) -- longe do mapa: as entradas do mapa publicado dormem
local camera = { CFrame = CFrame.new(O + Vector3.new(0, 8, 40)) }
_G.WorldLifeTestPlayer = fakePlayer
_G.WorldLifeTestCamera = camera

local root = Instance.new("Folder")
root.Name = "WorldLifeTest"
root.Parent = Workspace

local function newPart(parent, name, size, cf, props)
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Anchored = true
	for k, v in props or {} do
		p[k] = v
	end
	p.Parent = parent
	return p
end
local function ghost(parent, cf)
	return newPart(parent, "Anchor", Vector3.new(0.2, 0.2, 0.2), cf, { Transparency = 1, CanCollide = false, CanQuery = false })
end
local function anchorModel(name, cf, attrs)
	local m = Instance.new("Model")
	m.Name = name
	for k, v in attrs do
		m:SetAttribute(k, v)
	end
	ghost(m, cf)
	return m
end
-- modelo de mentira para o Swaps: peças no frame dele (a origem em 0) e a peça Pivot
local function template(name, parts)
	local t = Instance.new("Model")
	t.Name = name
	for _, item in parts do
		newPart(t, item[1], item[2], item[3], item[4])
	end
	newPart(t, "Pivot", Vector3.new(0.2, 0.2, 0.2), CFrame.new(), { Transparency = 1 })
	return t
end
local function v3(v) return { v.X, v.Y, v.Z } end
-- o giro de `now` em relação a `base`, no frame de `base`: o ângulo (radianos) e o eixo (local), e o quanto o pivô andou
local function turn(base, now)
	local rel = base:ToObjectSpace(now)
	local axis, angle = rel:ToAxisAngle()
	if angle > math.pi then
		angle = 2 * math.pi - angle
	end
	return angle, axis, rel.Position.Magnitude
end

-- 1. chafariz
local fonte = anchorModel("Fonte", CFrame.new(O), { Fountain = true })
local fghost = fonte.Anchor
local function jet(cf, style, reach, rise, drop)
	local a = Instance.new("Attachment")
	a.Name = "Jato"
	a.CFrame = cf
	a:SetAttribute("Style", style)
	a:SetAttribute("Reach", reach)
	a:SetAttribute("Rise", rise)
	a:SetAttribute("Drop", drop)
	a.Parent = fghost
	return a
end
jet(CFrame.lookAt(Vector3.new(6.3, 1.4, 0), Vector3.new(0, 1.4, 0)), "Esguicho", 4.2, 1.55, 0.2)
jet(CFrame.lookAt(Vector3.new(0, 9.45, 1.98), Vector3.new(0, 9.45, 5)), "Taca", 1.6, 0.8, 2.5)
jet(CFrame.new(0, 1, 8), "Nada", 1, 1, 1)
fonte.Parent = root

-- 2. gaivotas
local spot = newPart(root, "Gaivotas", Vector3.new(1, 1, 1), CFrame.new(O + Vector3.new(0, 30, 0)), { Transparency = 1, CanCollide = false })
spot:SetAttribute("Gulls", 3)

-- 3. neon: um lugar onde o letreiro sorteia "pisca" com período curto (o sorteio é pela posição)
local signAt
for k = 0, 400 do
	local p = O + Vector3.new(-30 - k * 0.37, 6, 0)
	local plan = R.BlinkPlan(R.Hash(p.X, p.Y, p.Z, 1), R.Hash(p.X, p.Y, p.Z, 2), R.Hash(p.X, p.Y, p.Z, 3), W.Blink)
	if plan.mode == "pisca" and plan.period < 1.6 then
		signAt = p
		out.signPlan = plan
		break
	end
end
local sign = anchorModel("Letreiro", CFrame.new(signAt), { Blink = "Neon" })
local clone = Instance.new("Model")
clone.Name = "Model3D"
local neonPart = newPart(clone, "Neon_FF00FF_Neon", Vector3.new(4, 0.3, 0.3), CFrame.new(signAt), { Material = Enum.Material.Neon, Color = Color3.fromRGB(255, 0, 255) })
local board = newPart(clone, "Placa_101010", Vector3.new(4, 2, 0.2), CFrame.new(signAt - Vector3.new(0, 1, 0)), { Color = Color3.fromRGB(16, 16, 16) })
clone.Parent = sign
sign.Parent = root
local blocks = anchorModel("LetreiroBlocos", CFrame.new(signAt + Vector3.new(0, 5, 0)), { Blink = "Neon" })
local blockNeon = newPart(blocks, "BladeNeon", Vector3.new(4, 0.3, 0.3), CFrame.new(signAt + Vector3.new(0, 5, 0)), { Material = Enum.Material.Neon, Color = Color3.fromRGB(0, 255, 255) })
blocks.Parent = root

-- 4. balanço: o varal inteiro (número) e as bandeirinhas (peça que se mexe Flag do Swaps)
local varalCF = CFrame.new(O + Vector3.new(20, 10, 0)) * CFrame.Angles(0, math.rad(30), math.rad(-5))
local varal = anchorModel("Varal", varalCF, { Sway = 6 })
local vclone = Instance.new("Model")
vclone.Name = "Model3D"
newPart(vclone, "Lampada1_FF0000_Neon", Vector3.new(0.4, 0.6, 0.4), varalCF * CFrame.new(0, -1, 0))
newPart(vclone, "Cabo_222222", Vector3.new(10, 0.1, 0.1), varalCF)
vclone.WorldPivot = varalCF
vclone.Parent = varal
varal.Parent = root
local arco = anchorModel("Arco", CFrame.new(O + Vector3.new(-10, 0, -20)), { Sway = "Flag:10", Pivot_Flag = Vector3.new(0, 5, 0), Axis_Flag = Vector3.new(0, 0, 1) })
Swaps.Apply(arco, template("ArcoTeste", { { "Flag_FF0000", Vector3.new(0.1, 1, 3), CFrame.new(0, 4.4, 0) }, { "Pillar_FFFFFF", Vector3.new(1, 5, 1), CFrame.new(0, 2.5, -4) } }))
arco.Parent = root

-- 5. barco
local barcoCF = CFrame.new(O + Vector3.new(40, 0, 10)) * CFrame.Angles(0, math.rad(70), 0)
local barco = anchorModel("Barco", barcoCF, { Bob = true })
local bclone = Instance.new("Model")
bclone.Name = "Model3D"
newPart(bclone, "Casco_FFFFFF", Vector3.new(4, 1, 10), barcoCF * CFrame.new(0, 0.2, 0))
bclone.WorldPivot = barcoCF
bclone.Parent = barco
barco.Parent = root

-- 6. giro: a roda e o item da vitrine
local roda = anchorModel("Roda", CFrame.new(O + Vector3.new(0, 0, -40)), { Spin = "Roda:30", Pivot_Roda = Vector3.new(0, 5, 0), Axis_Roda = Vector3.new(0, 0, 1) })
Swaps.Apply(roda, template("RodaTeste", { { "Roda_00FF00", Vector3.new(1, 1, 1), CFrame.new(2, 5, 0) }, { "Base_FFFFFF", Vector3.new(2, 2, 2), CFrame.new(0, 1, 0) } }))
roda.Parent = root
local item = anchorModel("LootItem", CFrame.new(O + Vector3.new(-20, 2, 10)), { Spin = "Item:6", Pivot_Item = Vector3.zero, Axis_Item = Vector3.yAxis })
Swaps.Apply(item, template("ItemTeste", { { "Item_FF0000", Vector3.new(1, 2, 0.4), CFrame.new(0, 1, 0) } }))
item.Parent = root

-- 7. relógio (o mostrador para -Z; o eixo entra na torre: +Z)
local relogio = anchorModel("Relogio", CFrame.new(O + Vector3.new(30, 0, -30)), { Clock = true, Pivot_Ponteiro = Vector3.new(0, 10, -1), Axis_Ponteiro = Vector3.new(0, 0, 1), Pivot_PonteiroMin = Vector3.new(0, 10, -1.1), Axis_PonteiroMin = Vector3.new(0, 0, 1) })
Swaps.Apply(relogio, template("RelogioTeste", {
	{ "Ponteiro_222222", Vector3.new(0.2, 1.2, 0.05), CFrame.new(0, 10.6, -1) },
	{ "PonteiroMin_222222", Vector3.new(0.15, 1.8, 0.05), CFrame.new(0, 10.9, -1.1) },
	{ "Torre_FFFFFF", Vector3.new(2, 12, 2), CFrame.new(0, 6, 0) },
}))
relogio.Parent = root
-- os pivôs de parada, antes do Start (depois, o laço já mexe)
local hourBase = relogio.Model3D.Ponteiro:GetPivot()
local minBase = relogio.Model3D.PonteiroMin:GetPivot()
local rodaMover = roda.Model3D.Roda
local rodaBase = rodaMover:GetPivot()
local flagMover = arco.Model3D.Flag
local flagBase = flagMover:GetPivot()
local itemMover = item.Model3D.Item

local wlOk, WorldLife = pcall(require, holder.WorldLife)
out.loaded = wlOk
if not wlOk then
	out.loadErr = tostring(WorldLife)
	return HttpService:JSONEncode(out)
end
local startOk, startErr = pcall(WorldLife.Start)
out.started = startOk
out.startErr = if startOk then nil else tostring(startErr)

-- 8. máquina de dinheiro como o PlotBuilder monta: chega depois do Start, sem Anchor e sem Model3D
local farmAt = O + Vector3.new(60, 0, 0)
local farm = Instance.new("Model")
farm.Name = "FarmMachine1"
newPart(farm, "Body", Vector3.new(3, 3, 3), CFrame.new(farmAt + Vector3.new(0, 1.5, 0)))
local rolo = Instance.new("Model")
rolo.Name = "Rolo"
newPart(rolo, "Rolo_FFFFFF", Vector3.new(2, 0.4, 0.4), CFrame.new(farmAt + Vector3.new(0, 3.2, 0.8)))
rolo.WorldPivot = CFrame.fromMatrix(farmAt + Vector3.new(0, 3.2, 0.8), Vector3.zAxis, Vector3.xAxis)
rolo.Parent = farm
local nota = Instance.new("Model")
nota.Name = "Nota"
newPart(nota, "Nota_3CB450", Vector3.new(1.2, 0.05, 0.6), CFrame.new(farmAt + Vector3.new(0, 2.6, 1.4)))
local notaBase = CFrame.fromMatrix(farmAt + Vector3.new(0, 2.6, 1.4), Vector3.xAxis, Vector3.zAxis) -- o eixo (UpVector) para +Z
nota.WorldPivot = notaBase
nota.Parent = farm
farm:SetAttribute("Spin", "Rolo:40")
farm:SetAttribute("Print", "Nota:1.2")
local roloBase = rolo:GetPivot()
task.wait(0.05)
farm.Parent = root


-- deixa o laço rodar e mede
local samples = { varalTurn = 0, varalMove = 0, varalOffAxis = 0, flagTurn = 0, flagOffAxis = 0, flagMove = 0, bobMax = 0, bobTilt = 0,
	neonOn = 0, neonOff = 0, offColorOk = true, blockOff = 0, boardChanged = false, notaMin = math.huge, notaMax = -math.huge,
	notaOffAxis = 0, gullMoved = false, gullFar = 0, gullCount = 0 }
local lastGull = nil
local t0 = os.clock()
while os.clock() - t0 < 3.2 do
	task.wait(0.07)
	-- o varal gira em volta do X da âncora (a corda); as bandeirinhas, em volta do Y do pivô delas (o eixo do Swaps)
	local a, axis, moved = turn(varalCF, vclone:GetPivot())
	samples.varalTurn = math.max(samples.varalTurn, a)
	samples.varalMove = math.max(samples.varalMove, moved)
	if a > 1e-3 then
		samples.varalOffAxis = math.max(samples.varalOffAxis, 1 - math.abs(axis.X))
	end
	a, axis, moved = turn(flagBase, flagMover:GetPivot())
	samples.flagTurn = math.max(samples.flagTurn, a)
	samples.flagMove = math.max(samples.flagMove, moved)
	if a > 1e-3 then
		samples.flagOffAxis = math.max(samples.flagOffAxis, 1 - math.abs(axis.Y))
	end
	local bp = barcoCF:ToObjectSpace(bclone:GetPivot())
	samples.bobMax = math.max(samples.bobMax, math.abs(bp.Position.Y))
	samples.bobTilt = math.max(samples.bobTilt, (turn(barcoCF, bclone:GetPivot())))
	if neonPart.Material == Enum.Material.Neon then
		samples.neonOn += 1
	else
		samples.neonOff += 1
		local c = neonPart.Color
		if math.abs(c.R - W.Blink.Dim) > 0.02 or c.G > 0.02 or math.abs(c.B - W.Blink.Dim) > 0.02 then
			samples.offColorOk = false
		end
	end
	if blockNeon.Material ~= Enum.Material.Neon then
		samples.blockOff += 1
	end
	if board.Material ~= Enum.Material.SmoothPlastic and board.Material ~= Enum.Material.Plastic then
		samples.boardChanged = true
	end
	local np = notaBase:ToObjectSpace(nota:GetPivot())
	samples.notaMin = math.min(samples.notaMin, np.Position.Y)
	samples.notaMax = math.max(samples.notaMax, np.Position.Y)
	samples.notaOffAxis = math.max(samples.notaOffAxis, math.abs(np.Position.X) + math.abs(np.Position.Z))
	local wl = Workspace:FindFirstChild("WorldLife")
	if wl then
		local count, first = 0, nil
		for _, g in wl:GetChildren() do
			if g.Name == "Gaivota" then
				count += 1
				local corpo = g:FindFirstChild("Corpo")
				if corpo then
					first = first or corpo.Position
					local d = corpo.Position - spot.Position
					samples.gullFar = math.max(samples.gullFar, Vector3.new(d.X, 0, d.Z).Magnitude)
				end
			end
		end
		samples.gullCount = count
		if first and lastGull and (first - lastGull).Magnitude > 0.05 then
			samples.gullMoved = true
		end
		lastGull = first
	end
end
out.samples = samples

-- o chafariz
local function jetInfo(boca)
	local fx = boca:FindFirstChild("Gotas")
	local beam = boca:FindFirstChild("Fio")
	local info = { fx = fx ~= nil, fxOn = fx and fx.Enabled, beam = beam ~= nil }
	if fx then
		info.speed = fx.Speed.Min
		info.dir = fx.EmissionDirection.Name
		info.rate = fx.Rate
	end
	info.axis = v3(boca.WorldAxis)
	info.pos = v3(boca.WorldPosition)
	if beam then
		info.beamOn = beam.Enabled
		info.c0, info.c1 = beam.CurveSize0, beam.CurveSize1
		info.endPos = beam.Attachment1 and v3(beam.Attachment1.WorldPosition)
		info.endAxis = beam.Attachment1 and v3(beam.Attachment1.WorldAxis)
	end
	return info
end
out.jets = {}
for _, c in fghost:GetChildren() do
	if c.Name == "JatoBoca" then
		table.insert(out.jets, jetInfo(c))
	end
end
table.sort(out.jets, function(a, b) return a.pos[2] < b.pos[2] end) -- o esguicho (baixo) primeiro
local g = W.Fountain.Gravity
local expect = {}
for _, case in { { 4.2, 1.55, 0.2, Vector3.new(-1, 0, 0), O + Vector3.new(6.3, 1.4, 0) }, { 1.6, 0.8, 2.5, Vector3.new(0, 0, 1), O + Vector3.new(0, 9.45, 1.98) } } do
	local vh, vy, T = R.Jet(case[1], case[2], case[3], g)
	local c0, c1, endVy = R.JetCurve(vh, vy, g, T)
	local v0 = (case[4] * vh + Vector3.yAxis * vy)
	local v1 = (case[4] * vh + Vector3.yAxis * endVy)
	table.insert(expect, { speed = v0.Magnitude, axis = v3(v0.Unit), c0 = c0, c1 = c1, pos = v3(case[5]),
		endPos = v3(case[5] + case[4] * case[1] - Vector3.yAxis * case[3]), endAxis = v3(v1.Unit) })
end
out.jetExpect = expect

-- as gaivotas: peças sem colisão nem consulta
local wl = Workspace:FindFirstChild("WorldLife")
out.gullParts, out.gullSolid = 0, false
if wl then
	for _, gm in wl:GetChildren() do
		if gm.Name == "Gaivota" then
			for _, p in gm:GetChildren() do
				if p:IsA("BasePart") then
					out.gullParts += 1
					out.gullSolid = out.gullSolid or p.CanCollide or p.CanQuery or p.CanTouch
				end
			end
		end
	end
end

-- a roda, o relógio e a máquina de dinheiro
local axis
out.rodaTurn, axis, out.rodaMove = turn(rodaBase, rodaMover:GetPivot())
out.rodaAxis = 1 - math.abs(axis.Y)
out.roloTurn, axis = turn(roloBase, rolo:GetPivot())
out.roloAxis = 1 - math.abs(axis.Y)
local notaPart = nota:FindFirstChildWhichIsA("BasePart")
local notas = notaPart and notaPart:FindFirstChild("Notas")
out.notaFx = notas ~= nil and notas:FindFirstChildWhichIsA("ParticleEmitter") ~= nil
-- relógio: o giro de cada ponteiro em volta do eixo (a hora do DayCycle na hora da medida)
local hour, minute = R.ClockHands(DayCycle.ClockAt(Workspace:GetServerTimeNow(), Config.DayCycle))
local function turned(base, now)
	local rel = base:ToObjectSpace(now)
	local _, y = rel:ToEulerAnglesYXZ()
	return y
end
out.clock = { hour = hour, minute = minute, hourGot = turned(hourBase, relogio.Model3D.Ponteiro:GetPivot()),
	minuteGot = turned(minBase, relogio.Model3D.PonteiroMin:GetPivot()) }

-- o item escondido para; tirado do mapa e posto de volta, gira de novo
for _, p in itemMover:GetChildren() do
	if p:IsA("BasePart") then p.Transparency = 1 end
end
task.wait(0.2)
local hiddenA = itemMover:GetPivot()
task.wait(0.5)
out.itemHiddenTurn = turn(hiddenA, itemMover:GetPivot())
for _, p in itemMover:GetChildren() do
	if p:IsA("BasePart") then p.Transparency = 0 end
end
item.Parent = nil
task.wait(0.3)
item.Parent = root
task.wait(0.2)
local backA = itemMover:GetPivot()
task.wait(0.5)
out.itemBackTurn = turn(backA, itemMover:GetPivot())

-- longe da câmera: o neon fica aceso, os jatos e as gaivotas somem
camera.CFrame = CFrame.new(O + Vector3.new(5000, 0, 0))
task.wait(0.3)
out.farNeon = neonPart.Material == Enum.Material.Neon and neonPart.Color == Color3.fromRGB(255, 0, 255)
out.farJets = 0
for _, c in fghost:GetChildren() do
	local fx = c.Name == "JatoBoca" and c:FindFirstChild("Gotas")
	if fx and fx.Enabled then out.farJets += 1 end
end
local wl2 = Workspace:FindFirstChild("WorldLife")
out.farGulls = 0
if wl2 then
	for _, gm in wl2:GetChildren() do
		if gm.Name == "Gaivota" then out.farGulls += 1 end
	end
end

-- "gráficos baixos": metade dos jatos e das gaivotas
camera.CFrame = CFrame.new(O + Vector3.new(0, 8, 40))
fakePlayer:SetAttribute("LowGfx", true)
task.wait(0.3)
out.lowJets = 0
for _, c in fghost:GetChildren() do
	local fx = c.Name == "JatoBoca" and c:FindFirstChild("Gotas")
	if fx and fx.Enabled then out.lowJets += 1 end
end
out.lowGulls = 0
for _, gm in (Workspace:FindFirstChild("WorldLife") or Instance.new("Folder")):GetChildren() do
	if gm.Name == "Gaivota" then out.lowGulls += 1 end
end

-- ligados pelo próprio jogo (LowGfxAuto): a gaivota que sobra só sai quando ninguém está vendo
do
	local r = {}
	out.auto = r
	local function gulls()
		local n = 0
		for _, gm in (Workspace:FindFirstChild("WorldLife") or Instance.new("Folder")):GetChildren() do
			n += if gm.Name == "Gaivota" then 1 else 0
		end
		return n
	end
	fakePlayer:SetAttribute("LowGfx", false)
	camera.CFrame = CFrame.lookAt(O + Vector3.new(0, 30, 120), O + Vector3.new(0, 30, 0))
	task.wait(0.4)
	r.before = gulls()
	fakePlayer:SetAttribute("LowGfxAuto", true)
	fakePlayer:SetAttribute("LowGfx", true)
	task.wait(1)
	r.watched = gulls()
	camera.CFrame = CFrame.lookAt(O + Vector3.new(0, 30, 120), O + Vector3.new(0, 30, 400)) -- de costas para elas
	task.wait(0.4)
	r.away = gulls()
	fakePlayer:SetAttribute("LowGfx", false)
	task.wait(0.4)
	r.back = gulls()
	fakePlayer:SetAttribute("LowGfxAuto", nil)
end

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

    def near(a, b, tol=0.01):
        return all(abs(x - y) <= tol for x, y in zip(a, b))

    fmt = lambda v: "(" + ", ".join(f"{x:.2f}" for x in v) + ")"  # noqa: E731
    row(out.get("loaded"), "o WorldLife.luau carrega" + ("" if out.get("loaded") else f": {out.get('loadErr')}"))
    if not out.get("loaded"):
        return failures
    row(out.get("started"), "WorldLife.Start sem erro" + ("" if out.get("started") else f": {out.get('startErr')}"))

    jets, want = out["jets"], out["jetExpect"]
    row(len(jets) == 2, f"chafariz: 2 jatos montados, o de estilo desconhecido fica de fora ({len(jets)})")
    for name, got, exp, beam in zip(("esguicho", "taça"), jets, want, (True, True)):
        row(got["fx"] and got["fxOn"] and got.get("dir") == "Right", f"{name}: gotas ligadas, saindo pela direita do Attachment ({got.get('dir')})")
        row(abs(got.get("speed", 0) - exp["speed"] * 0.97) < 1e-3, f"{name}: velocidade da boca {got.get('speed', 0):.2f} (esperado {exp['speed'] * 0.97:.2f})")
        row(near(got["pos"], exp["pos"], 1e-3) and near(got["axis"], exp["axis"], 1e-3),
            f"{name}: a boca em {fmt(got['pos'])} com o eixo na direção da água {fmt(got['axis'])} (esperado {fmt(exp['axis'])})")
        row(got["beam"] == beam and got.get("beamOn"), f"{name}: o fio d'água (Beam) ligado")
        if got["beam"]:
            row(abs(got["c0"] - exp["c0"]) < 1e-3 and abs(got["c1"] - exp["c1"]) < 1e-3,
                f"{name}: a curva do Beam é o arco (CurveSize0 {got['c0']:.3f} e CurveSize1 {got['c1']:.3f}; esperado {exp['c0']:.3f} e {exp['c1']:.3f})")
            row(near(got["endPos"], exp["endPos"], 1e-3) and near(got["endAxis"], exp["endAxis"], 1e-3),
                f"{name}: o fim em {fmt(got['endPos'])}, onde a água cai, com o eixo para onde ela vai")

    s = out["samples"]
    G = (14, 26)  # Config.WorldLife.Gulls: Spread e o maior Radius
    row(s["gullCount"] == 3 and out["gullParts"] == 24 and not out["gullSolid"],
        f"gaivotas: 3 voando, 8 peças cada, sem colisão, toque nem consulta ({s['gullCount']}, {out['gullParts']} peças)")
    row(s["gullMoved"] and 0 < s["gullFar"] <= sum(G) + 0.5, f"gaivotas: andam, a até {s['gullFar']:.1f} studs do ponto (até {sum(G)})")
    plan = out.get("signPlan") or {}
    row(s["neonOn"] > 3 and s["neonOff"] > 3 and s["offColorOk"],
        f"neon do modelo pisca ({plan.get('mode')}, período {plan.get('period', 0):.2f} s): aceso {s['neonOn']}, apagado {s['neonOff']} vezes, apagado = plástico escuro")
    row(s["blockOff"] > 0 and not s["boardChanged"], f"neon em blocos (sem o modelo) pisca também ({s['blockOff']} vezes apagado); a placa não muda")
    row(out["farNeon"], "longe da câmera, o neon volta aceso (Neon, na cor dele)")
    row(0.01 < s["varalTurn"] <= math.radians(6) + 1e-4 and s["varalOffAxis"] < 1e-4 and s["varalMove"] < 1e-3,
        f"varal: gira até {math.degrees(s['varalTurn']):.2f} graus (Sway 6) em volta da corda (o X da âncora), sem sair do lugar "
        f"(fora do eixo {s['varalOffAxis']:.1e}, andou {s['varalMove']:.1e})")
    row(0.01 < s["flagTurn"] <= math.radians(10) + 1e-4 and s["flagOffAxis"] < 1e-4 and s["flagMove"] < 1e-3,
        f"bandeirinhas: giram até {math.degrees(s['flagTurn']):.2f} graus (Sway Flag:10) em volta do eixo delas (Flag do Swaps) "
        f"(fora do eixo {s['flagOffAxis']:.1e}, andou {s['flagMove']:.1e})")
    row(0.03 < s["bobMax"] <= 0.15 + 1e-4 and 0 < s["bobTilt"] <= math.radians(1.6 + 0.9) + 1e-3,
        f"barco: sobe e desce até {s['bobMax']:.3f} (±0,15) e inclina {math.degrees(s['bobTilt']):.2f} graus")
    row(out["rodaTurn"] > 0.05 and out["rodaAxis"] < 1e-4 and out["rodaMove"] < 1e-3,
        f"roda: gira {math.degrees(out['rodaTurn']):.0f} graus em volta do eixo, sem sair do lugar")
    row(out["itemHiddenTurn"] < 1e-4, f"item da vitrine escondido (transparente): para ({math.degrees(out['itemHiddenTurn']):.3f} graus)")
    row(out["itemBackTurn"] > 0.01, f"item tirado do mapa e posto de volta: gira de novo ({math.degrees(out['itemBackTurn']):.1f} graus)")

    c = out["clock"]

    def diff(a, b):
        return abs((a - b + math.pi) % (2 * math.pi) - math.pi)

    row(diff(c["hourGot"], c["hour"]) < 0.02 and diff(c["minuteGot"], c["minute"]) < 0.12,
        f"relógio: o das horas em {math.degrees(c['hourGot']):.1f} graus (esperado {math.degrees(c['hour']):.1f}), "
        f"o dos minutos em {math.degrees(c['minuteGot']):.1f} (esperado {math.degrees(c['minute']):.1f})")
    row(out["roloTurn"] > 0.05 and out["roloAxis"] < 1e-4, f"máquina (PlotBuilder): o Rolo gira {math.degrees(out['roloTurn']):.0f} graus em volta do eixo")
    row(s["notaMin"] < 0.2 and 0.6 < s["notaMax"] <= 0.8 + 1e-3 and s["notaOffAxis"] < 1e-3 and out["notaFx"],
        f"máquina: a Nota sai pelo eixo dela de {s['notaMin']:.2f} até {s['notaMax']:.2f} studs (Slide 0,8), com os brilhos")
    row(out["farJets"] == 0 and out["farGulls"] == 0, f"longe da câmera: jatos desligados e gaivotas fora ({out['farJets']}, {out['farGulls']})")
    row(out["lowJets"] == 1 and out["lowGulls"] == 2, f"gráficos baixos: metade dos jatos ({out['lowJets']} de 2) e das gaivotas ({out['lowGulls']} de 3)")
    a = out.get("auto") or {}
    row([a.get(k) for k in ("before", "watched", "away", "back")] == [3, 3, 2, 3],
        f"ligados pelo jogo: nenhuma gaivota some à vista ({a.get('watched')} de {a.get('before')}); de costas ficam {a.get('away')}; de volta: {a.get('back')}")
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
