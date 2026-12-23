--[[
	RobberyScene (ModuleScript em StarterPlayer > StarterPlayerScripts): a câmera de cinema do roubo, só na tela de quem rouba. A cena em si (o
	corpo, o caixa, o dinheiro) é o RobStage e aparece para todo mundo; as câmeras de cada loja são os Shots do Shared/RobActs.
	Passa no primeiro roubo de cada loja nesta visita (e no primeiro de cada jeito de roubar as vitrines: Shared/RobItems) e depois de vez em
	quando (Config.RobberyFX.Scene.Every), com as faixas pretas e o PULAR. Quem pula não vê mais aquela; quem pula Config.RobberyFX.Scene.Skips
	vezes não vê mais nenhuma. Com "menos movimento", nunca.
	As vitrines ficam perto de paredes e a pessoa pode estar de qualquer lado: a câmera da cena delas entra espelhada se do outro lado tem mais
	espaço, chega mais perto em vez de atravessar alguma coisa e, sem espaço nenhum (Scene.Near), não entra: fica só a cena, com a câmera da pessoa.
	Nunca atrapalha o roubo nem a fuga: a câmera volta na hora se a cena acaba (a pessoa andou, pulou, tem segurança atrás), se ela apanha, ou se
	a base dela é invadida. E o segurar não pode cair porque a câmera mudou:
	  • com vários prompts por perto, o Roblox escolhe pela direção da câmera: só o do caixa fica ligado (PromptFilter.Focus);
	  • no celular o nosso botão vai para um lugar fixo (PromptUI.Dock); sem ele, a câmera só entra depois do segurar;
	  • se mesmo assim um segurar cair com o botão ainda apertado, daí em diante a câmera só entra depois dele.
	  • RobberyScene.Ask(stage, cena, prompt)  uma cena minha começou: quer câmera? (cena = o nome dela para a conta: a loja, ou "item:" e o jeito)
	  • RobberyScene.Step(stage)               a cada quadro dela
	  • RobberyScene.Count(cena)               o roubo valeu
	  • RobberyScene.Lost(stage, prompt)       o segurar caiu antes da hora
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local RobPose = require(Shared:WaitForChild("RobPose"))
local Alarm = require(script.Parent:WaitForChild("Alarm"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local PromptFilter = require(script.Parent:WaitForChild("PromptFilter"))
local PromptUI = require(script.Parent:WaitForChild("PromptUI"))
local RobStage = require(script.Parent:WaitForChild("RobStage"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Wayfinder = require(script.Parent:WaitForChild("Wayfinder"))

local RobberyScene = {}

local S = Config.RobberyFX.Scene
-- as telas que ficam: a própria cena, o botão que está sendo segurado, o ASSALTO! e a borda do alarme
local KEEP = { AvenidaCinema = true, AvenidaPrompts = true, AvenidaHeist = true, AvenidaAlarmEdge = true }

type Ask = { stage: RobStage.Stage, shop: string, prompt: ProximityPrompt, flip: boolean }
local asked: Ask? = nil
local robbed: { [string]: number } = {} -- quantas vezes cada cena valeu nesta visita
local refused: { [string]: boolean } = {}
local skips = 0
local shaky = false -- a câmera da cena já derrubou um segurar

-- o que não tapa a câmera: as pessoas e os enfeites da cena
local function sieve(): RaycastParams
	local skip: { Instance } = { FX.Folder() }
	for _, p in Players:GetPlayers() do
		if p.Character then
			table.insert(skip, p.Character)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = skip
	return params
end

-- do ponto olhado até a câmera, quanto dá para andar sem bater em nada (studs)
local function room(look: Vector3, eye: Vector3, params: RaycastParams): number
	local way = eye - look
	local hit = workspace:Spherecast(look, S.Lens, way, params)
	return if hit then hit.Distance else way.Magnitude
end

-- a cena cabe aqui? de um lado ou do outro: nil = não cabe
local function side(stage: RobStage.Stage): boolean?
	local params = sieve()
	local best, flip = 0, false
	for _, other in { false, true } do
		local worst = 1
		for _, shot in stage.act.Shots do
			for _, v in { shot.A, shot.B or shot.A } do
				local k = if other then -1 else 1
				local look = stage.frame * Vector3.new(v.Look[1] * k, v.Look[2], v.Look[3])
				local eye = stage.frame * Vector3.new(v.Pos[1] * k, v.Pos[2], v.Pos[3])
				worst = math.min(worst, room(look, eye, params) / (eye - look).Magnitude)
			end
		end
		if worst > best + 0.05 then
			best, flip = worst, other
		end
	end
	return if best >= S.Near then flip else nil
end

function RobberyScene.Ask(stage: RobStage.Stage, shop: string, prompt: ProximityPrompt)
	local wanted = not UI.lessMotion() and not refused[shop] and skips < S.Skips and (robbed[shop] or 0) % S.Every == 0
	local flip: boolean? = false
	if wanted and stage.item then
		flip = side(stage)
	end
	asked = if wanted and flip ~= nil then { stage = stage, shop = shop, prompt = prompt, flip = flip } else nil
end

function RobberyScene.Count(shop: string)
	robbed[shop] = (robbed[shop] or 0) + 1
end

function RobberyScene.Lost(stage: RobStage.Stage, prompt: ProximityPrompt)
	if stage.filmed and PromptUI.Pressed(prompt) then
		shaky = true
	end
end

local function film(ask: Ask)
	local stage = ask.stage
	local humanoid = stage.character:FindFirstChildOfClass("Humanoid")
	local health = if humanoid then humanoid.Health else 0
	local params = if stage.item then sieve() else nil
	local function at(): (CFrame?, number?)
		local camera = workspace.CurrentCamera
		if stage.over or stage.leaving or not (camera and humanoid) or humanoid.Health < health - 0.5 or Alarm.IsActive() then
			return nil
		end
		local phase, t, clock = RobStage.Clock(stage, os.clock())
		local size = camera.ViewportSize
		local cf, fov, far = RobPose.Camera(stage.act, phase, t, stage.hold, size.X / math.max(1, size.Y), stage.beats, clock, ask.flip)
		cf = stage.frame * cf
		if params then
			local look = cf.Position + cf.LookVector * far
			cf += cf.LookVector * math.max(0, far - room(look, cf.Position, params))
		end
		return cf, fov
	end
	local function free()
		stage.filmed = false
		PromptFilter.Focus(nil)
		PromptUI.Dock(false)
		Wayfinder.Veil(false)
	end
	stage.filmed = true
	Wayfinder.Veil(true)
	if not stage.finished then
		PromptFilter.Focus(ask.prompt)
		PromptUI.Dock(true)
	end
	local on = Cutscenes.Film(at, {
		keep = KEEP,
		blend = S.Blend,
		out = S.Out,
		skip = function()
			refused[ask.shop] = true
			skips += 1
		end,
		done = free,
	})
	if not on then
		free()
	end
end

function RobberyScene.Step(stage: RobStage.Stage)
	local ask = asked
	if not ask or ask.stage ~= stage then
		return
	end
	if stage.over or stage.leaving then
		asked = nil
		return
	end
	local steady = not shaky and (PromptUI.Ready() or UserInputService:GetLastInputType() ~= Enum.UserInputType.Touch)
	if stage.finished or steady then
		asked = nil
		film(ask)
	end
end

return RobberyScene
