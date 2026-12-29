--[[
	ScaffoldFX (ModuleScript em StarterPlayer > StarterPlayerScripts): o PRÓXIMO ANDAR À VISTA em cada tela. No alto de cada base com dono, a obra do próximo nível: o andaime,
	uma fileira de tijolos do minério que vem por etapa e, com o dinheiro todo na carteira, a fita de inauguração com o laço. Para o dono, a mesma etapa de perto: o palete
	de tijolos do lado da porta (do quintal não se vê o alto de um prédio). As contas são do Shared/ScaffoldRules; a etapa quem diz é o servidor (o atributo NextFloor
	do terreno). Nada aqui segura ninguém: sem colisão, toque nem raio, tudo na pasta dos efeitos, fora do Built (refazer a base não deixa duas).
	  • etapa nova: a fileira cai no lugar, uma de cada vez, e dá um pulinho. Etapa a menos (a pessoa gastou): a de cima só se apaga
	  • a base subiu de nível: na do dono, a obra espera a festa (BaseUp), some junto com o telhado antigo, e a do nível seguinte aparece quando ela acaba
	  • "menos movimento", ou de longe: tudo já no lugar. Gráficos leves: sem o guincho, sem as juntas, e só de mais perto
	  • sem o modelo (ID 0), ou enquanto ele não chega, as peças do Shared/ScaffoldLook
	  ScaffoldFX.Start()          liga (ClientMain); não volta
	  ScaffoldFX.Scan(first?)     uma volta agora (o laço chama; as conferências também)
	  ScaffoldFX.Site(terreno)    a obra que está na tela ali, ou nil
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Look = require(Shared:WaitForChild("ScaffoldLook"))
local Rules = require(Shared:WaitForChild("ScaffoldRules"))
local BaseUp = require(script.Parent:WaitForChild("BaseUp"))
local Kit = require(script.Parent:WaitForChild("DisputeKit"))
local FX = require(script.Parent:WaitForChild("FX"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))

local ScaffoldFX = {}

local EVERY = 0.25 -- de quanto em quanto tempo olha os terrenos (s)
local LIVELY = 300 -- de mais longe que isto da câmera, a etapa nova já aparece no lugar (studs)
local FADE = 0.25 -- o que sai se apaga em tanto (s)
local EDGE = 1.08 -- a obra que já aparece só some um pouco mais longe: na beirada ela não pisca
local ENOUGH = 3 -- tantos erros e a obra desliga: ela é só enfeite
local HALF = CFrame.Angles(0, math.pi, 0)
local LEAN: { [string]: any } = { Balde = false, Corda = false, Listra = false, Ferro = false, Junta = false, Mastro = false } -- o que os gráficos leves não mostram
local EXTRA: { [string]: any } = { Junta = false } -- e o que os lances de baixo não têm
for _, label in Rules.Extra do
	EXTRA[label] = false
end
local player = Players.LocalPlayer

type Piece = { Rig: any, T0: number?, Rung: boolean? } -- T0 = quando começa a chegar (nil = já está no lugar); Rung = já fez o barulhinho dela
type Site = {
	Level: number, Stage: number, Mine: boolean, Low: boolean, At: CFrame, PalletAt: CFrame, Scale: number, Tones: Rules.Tones,
	Base: { any }, Rows: { Piece }, Bow: Piece?, Pallet: any?, T0: number?, Busy: boolean,
}

local sites: { [number]: Site } = {}
local seen: { [number]: number } = {} -- o nível de cada terreno na última volta: mudou, a obra nova aparece crescendo
local leaving: { { Rig: any, T0: number } } = {}
local link: RBXScriptConnection? = nil
local failed = 0
local started = false

---------------------------------------------------------------------
-- As peças
---------------------------------------------------------------------

local function make(name: string, tones: Rules.Tones): any
	local rig = Kit.Model(name, Look)
	for i, part in rig.Parts do
		local label = string.match(rig.Labels[i], "^%a+") -- (as camadas do palete são Tijolo1 a Tijolo6)
		local tone = if label == "Tijolo" then tones.Body elseif label == "Claro" then tones.Other elseif label == "Fita" then tones.Ribbon elseif label == "FitaEscura" then tones.Knot
			elseif label == "Tubo" then tones.Tube else nil
		if tone then
			part.Color = SceneKit.Color(tone)
		end
	end
	return rig
end

local function leave(rig: any, lively: boolean)
	if lively then
		table.insert(leaving, { Rig = rig, T0 = os.clock() })
	else
		MalaModel.Drop(rig)
	end
end

local function rigs(site: Site): { any }
	local list = table.clone(site.Base)
	for _, row in site.Rows do
		table.insert(list, row.Rig)
	end
	if site.Bow then
		table.insert(list, site.Bow.Rig)
	end
	if site.Pallet then
		table.insert(list, site.Pallet)
	end
	return list
end

---------------------------------------------------------------------
-- O quadro
---------------------------------------------------------------------

-- há quanto tempo a peça começou a chegar (negativo = ainda espera a vez), e o barulhinho dela, uma vez só
local function clockOf(site: Site, piece: Piece, now: number, at: number, sound: string, volume: number, speed: number): number
	local t = if piece.T0 then now - piece.T0 else math.huge
	if piece.T0 and t >= at and not piece.Rung then
		piece.Rung = true
		if site.Mine then
			FX.Sound(sound, site.PalletAt.Position, volume, speed)
		end
	end
	return t
end

-- põe a obra inteira no lugar deste instante. true = alguma coisa ainda se mexe
local function pose(site: Site, now: number): boolean
	local busy, k, F = false, site.Scale, Rules.Fall
	local grown = if site.T0 then Rules.Pop(now - site.T0) else 1
	if grown == 1 then
		site.T0 = nil
	end
	busy = site.T0 ~= nil
	for i, rig in site.Base do -- (o segundo é o lance de baixo, no barraco)
		MalaModel.Put(rig, site.At * CFrame.new(0, -(i - 1) * (Rules.Top - Rules.Foot) * k * grown, 0), if i > 1 then EXTRA elseif site.Low then LEAN else nil, k * grown)
	end
	local moves: { [string]: any } = { Fita = false, FitaEscura = false } -- o palete: as camadas chegam junto com as fileiras
	for i = 1, Rules.Steps do
		local row, move = site.Rows[i], false :: any
		local t = if row then clockOf(site, row, now, F.Time, "Boing", 0.15, 1.4 + 0.05 * i) else -1
		if row and t >= 0 then
			local up, turned = Rules.Row(i)
			local lift = Rules.Drop(t)
			MalaModel.Put(row.Rig, site.At * CFrame.new(0, (up + lift) * k, 0) * (if turned then HALF else CFrame.identity), nil, k)
			move = CFrame.new(0, lift * Rules.Pallet.Lift, 0)
			if t >= F.Time + F.Rest then
				row.T0 = nil
			end
		end
		busy = busy or (row ~= nil and row.T0 ~= nil)
		moves["Tijolo" .. i], moves["Claro" .. i] = move, move
	end
	local bow = site.Bow
	if bow then
		local t = clockOf(site, bow, now, 0, "Letter", 0.3, 1)
		if t >= 0 then
			local s = Rules.Pop(t)
			local heart = Vector3.new(0, Rules.Heart, Look.Wall[2]) * k -- cresce a partir do laço, no meio da frente
			MalaModel.Put(bow.Rig, site.At * CFrame.new(heart * (1 - s)), if site.Low then LEAN else nil, k * s)
			moves.Fita, moves.FitaEscura = nil, nil
			if s == 1 then
				bow.T0 = nil
			end
		end
		busy = busy or bow.T0 ~= nil
	end
	if site.Pallet then
		MalaModel.Put(site.Pallet, site.PalletAt, moves, Rules.Pallet.Scale * grown)
	end
	return busy
end

local function step()
	local now, busy = os.clock(), false
	for _, site in sites do
		if site.Busy then
			site.Busy = pose(site, now)
			busy = busy or site.Busy
		end
	end
	for i = #leaving, 1, -1 do
		local gone = leaving[i]
		local u = (now - gone.T0) / FADE
		if u >= 1 then
			table.remove(leaving, i)
			MalaModel.Drop(gone.Rig)
		else
			busy = true
			for _, part in gone.Rig.Parts do
				part.LocalTransparencyModifier = math.max(0, u)
			end
		end
	end
	MalaModel.Flush()
	if not busy and link then
		link:Disconnect()
		link = nil
	end
end

local function drop(n: number, lively: boolean?)
	local site = sites[n]
	sites[n] = nil
	for _, rig in if site then rigs(site) else {} do
		leave(rig, lively == true)
	end
end

-- um erro aqui nunca pode sobrar para o resto da tela: tira tudo e, se repetir, desliga
local function safe(what: string, fn: (...any) -> (), ...: any)
	local ok, err = pcall(fn, ...)
	if ok then
		return
	end
	warn("[ScaffoldFX]", what, err)
	failed += 1
	for n in table.clone(sites) do
		pcall(drop, n)
	end
end

-- (o quadro só trabalha enquanto alguma coisa se mexe)
local function wake()
	safe("quadro", step)
	if not link and failed < ENOUGH then
		link = RunService.PreRender:Connect(function()
			safe("quadro", step)
		end)
	end
end

---------------------------------------------------------------------
-- As voltas
---------------------------------------------------------------------

-- a etapa mudou: as fileiras que faltam caem uma depois da outra, e as que sobram se apagam
local function change(site: Site, stage: number, lively: boolean)
	local F = Rules.Fall
	local start = os.clock() + (if site.T0 then Rules.Grow else 0)
	for i = site.Stage, stage + 1, -1 do
		leave(site.Rows[i].Rig, lively)
		site.Rows[i] = nil
	end
	for i = site.Stage + 1, stage do
		site.Rows[i] = { Rig = make("AndaimeFileira", site.Tones), T0 = if lively then start else nil }
		start += F.Gap
	end
	if stage >= Rules.Steps and not site.Bow then
		site.Bow = { Rig = make("AndaimeLaco", site.Tones), T0 = if lively then start + F.Time + F.Rest - F.Gap else nil }
	elseif stage < Rules.Steps and site.Bow then
		leave(site.Bow.Rig, lively)
		site.Bow = nil
	end
	site.Stage, site.Busy = stage, true
end

local function look(n: number, eye: Vector3, first: boolean?)
	local at, _, plot = Kit.Plot(n)
	local level, stage = tonumber(plot and plot:GetAttribute("BaseLevel")) or 1, plot and plot:GetAttribute("NextFloor")
	local place = if plot and type(stage) == "number" and plot:FindFirstChild("Built") then Rules.Place(level) else nil
	if not (at and plot and place) then -- vago, de quem está fora do jogo, ou no último nível
		seen[n] = nil
		drop(n)
		return
	end
	local mine = plot:GetAttribute("Owner") == player.UserId
	local fresh = seen[n] ~= nil and seen[n] ~= level
	if mine and fresh then
		local party, t = BaseUp.Stage()
		if party then -- a festa da base: a obra antiga vai embora com o telhado antigo, e a nova espera ela acabar
			if party == "playing" and (t or 0) >= Config.BaseUp.Shake then
				drop(n, true)
			end
			return
		end
	end
	seen[n] = level
	local here = at * CFrame.new(place.X, place.Y, place.Z)
	local low, far = SceneKit.Low(), (here.Position - eye).Magnitude
	local site: Site? = sites[n]
	if far > Rules.Far(low) * (if site then EDGE else 1) then
		drop(n)
		return
	end
	local lively = not first and far < LIVELY and not SceneKit.Still()
	if site then
		local stale = site.Level ~= level or site.Mine ~= mine or site.Low ~= low
		for _, rig in if stale then {} else rigs(site) do
			stale = stale or Kit.Late(rig) -- o modelo chegou depois: a mesma obra, agora com ele
		end
		if stale then
			drop(n)
			site = nil
		end
	end
	if not site then
		local tones, P = Rules.Tones(level) :: Rules.Tones, Rules.Pallet
		local new: Site = {
			Level = level, Stage = 0, Mine = mine, Low = low, At = here, PalletAt = at * CFrame.new(P.X, 0, P.Z) * CFrame.Angles(0, math.rad(P.Yaw), 0), Scale = place.Scale, Tones = tones,
			Base = {}, Rows = {}, T0 = if fresh and lively then os.clock() else nil, Busy = true,
		}
		sites[n] = new
		for i = 0, place.Lifts do
			new.Base[i + 1] = make("AndaimeBase", tones)
		end
		if mine then
			new.Pallet = make("AndaimePalete", tones)
		end
		change(new, stage, fresh and lively)
	elseif site.Stage ~= stage then
		change(site, stage, lively)
	end
end

function ScaffoldFX.Scan(first: boolean?)
	local camera = Workspace.CurrentCamera
	if not camera or failed >= ENOUGH then
		return
	end
	local eye = camera.CFrame.Position
	for n = 1, Config.Map.PlotCount do
		safe("terreno " .. n, look, n, eye, first)
	end
	local moving = #leaving > 0
	for _, site in sites do
		moving = moving or site.Busy
	end
	if moving and not link then
		wake()
	end
end

function ScaffoldFX.Site(n: number): Site?
	return sites[n]
end

function ScaffoldFX.Start()
	if started then
		return
	end
	started = true
	Workspace:WaitForChild("Plots", 60)
	ScaffoldFX.Scan(true)
	while failed < ENOUGH do
		task.wait(EVERY)
		ScaffoldFX.Scan()
	end
end

return ScaffoldFX
