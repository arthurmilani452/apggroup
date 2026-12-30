--[[
	RobberyScene (ModuleScript em StarterPlayer > StarterPlayerScripts): a câmera de cinema do roubo, só na tela de quem rouba. A cena em si (o
	corpo, o caixa, o dinheiro) é o RobStage e aparece para todo mundo; as câmeras de cada loja são os Shots do Shared/RobActs.
	Passa em todo roubo de caixa e, nas vitrines, quanto mais raro o item mais vezes (Config.RobberyFX.Scene.Every; a conta é do RobberyRules),
	com as faixas pretas e o PULAR. Quem pula não vê mais aquela; quem pula Config.RobberyFX.Scene.Skips vezes não vê mais nenhuma. Com "menos
	movimento", nunca. Segurança ou polícia vindo atrás não impede; a menos de Scene.Danger studs, ela não entra ou volta na hora. A do Lendário
	(Act.Live) tenta de novo na abertura da vitrine: é o prêmio de quem escapou do segurança e voltou.
	As vitrines ficam perto de paredes e a pessoa pode estar de qualquer lado: a câmera da cena delas entra espelhada se do outro lado tem mais
	espaço (a cena inteira passa para lá: RobPose.Mirror), gira em volta do ladrão até achar lugar, chega mais perto em vez de atravessar alguma coisa e, sem espaço nenhum (Scene.Near), não
	entra: fica só a cena, com a câmera da pessoa.
	Nunca atrapalha o roubo nem a fuga: a câmera volta na hora se a cena acaba (a pessoa andou, pulou), se o perigo chega perto, se ela apanha, ou
	se a base dela é invadida. E o segurar não pode cair porque a câmera mudou:
	  • com vários prompts por perto, o Roblox escolhe pela direção da câmera: só o do caixa fica ligado (PromptFilter.Focus);
	  • no celular o nosso botão vai para um lugar fixo (PromptUI.Dock); sem ele, a câmera só entra depois do segurar;
	  • se mesmo assim um segurar cair com o botão ainda apertado, daí em diante a câmera só entra depois dele.
	  • RobberyScene.Ask(stage, cena, prompt, raridade?)  uma cena minha começou: quer câmera? (cena = o nome dela para a conta: a loja, ou "item:"
	    e o jeito; raridade = a do item, nada no caixa)
	  • RobberyScene.Step(stage)               a cada quadro dela
	  • RobberyScene.Count(cena, comCâmera)    o roubo valeu
	  • RobberyScene.Lost(stage, prompt)       o segurar caiu antes da hora
	  • RobberyScene.Danger()                  segurança ou polícia chegando perto de mim?
	  • RobberyScene.Fits(cena, quadro)        a câmera desta cena cabe neste lugar? (e de que lado)
	  • RobberyScene.Sieve(quadro)             o que um raio em volta de uma vitrine atravessa: as pessoas, os enfeites da cena e a própria vitrine
]]

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local RobPose = require(Shared:WaitForChild("RobPose"))
local RobberyRules = require(Shared:WaitForChild("RobberyRules"))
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
local player = Players.LocalPlayer
-- as telas que ficam: a própria cena, o botão que está sendo segurado, o ASSALTO!, a borda do alarme, os lados escuros das vitrines e o aparelho
-- do hacker (a pessoa joga no meio da cena do Lendário; pular tira a câmera, nunca o desafio)
local KEEP = { AvenidaCinema = true, AvenidaPrompts = true, AvenidaHeist = true, AvenidaAlarmEdge = true, RobShade = true, AvenidaHacker = true }

-- last: a câmera só entra no fim (a abertura da vitrine do Lendário)
type Ask = { stage: RobStage.Stage, shop: string, prompt: ProximityPrompt, flip: boolean, turns: { [number]: number }?, last: boolean? }
local asked: Ask? = nil
local robbed: { [string]: number } = {} -- quantas vezes cada cena valeu nesta visita
local filmedAt: { [string]: number } = {} -- quantas tinham valido quando a câmera dela passou inteira pela última vez
local refused: { [string]: boolean } = {}
local skips = 0
local shaky = false -- a câmera da cena já derrubou um segurar

-- o que não tapa a câmera: as pessoas, os enfeites da cena e a própria vitrine (a caixa invisível em volta do pedestal e do vidro)
local function sieve(frame: CFrame): RaycastParams
	local skip: { Instance } = { FX.Folder() }
	for _, y in { -1, 1.5 } do
		for _, part in workspace:GetPartBoundsInRadius(frame * Vector3.new(0, y, 0), 0.8) do
			table.insert(skip, part)
		end
	end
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
RobberyScene.Sieve = sieve

-- do ponto olhado até a câmera, quanto dá para andar sem bater em nada (studs)
local function room(look: Vector3, eye: Vector3, params: RaycastParams): number
	local way = eye - look
	local hit = workspace:Spherecast(look, S.Lens, way, params)
	return if hit then hit.Distance else way.Magnitude
end

-- os giros que uma câmera experimenta em volta do ponto que ela olha, do menor ao maior (Shot.Turn = até quanto ela pode)
local TURNS = { 0, 15, -15, 30, -30, 45, -45, 60, -60, 80, -80, 100, -100 }

export type Side = { worst: number, where: number, turns: { [number]: number } }

-- a cena cabe aqui? cada câmera gira até achar espaço, e dos dois lados (a espelhada) fica o melhor: (espelhada?, os dois lados); nil = não cabe
function RobberyScene.Fits(act: any, frame: CFrame): (boolean?, { Side })
	local params = sieve(frame)
	local sides: { Side } = {}
	local scores = {}
	for i, k in { 1, -1 } do
		local side: Side = { worst = 1, where = 0, turns = {} }
		local score = 1
		for n, shot in act.Shots do
			local best, bestTurn, bestScore = 0, 0, -math.huge
			for _, turn in TURNS do
				if math.abs(turn) > (shot.Turn or 100) then
					continue
				end
				local left = 1
				for _, v in { shot.A, shot.B or shot.A } do
					local look = Vector3.new(v.Look[1] * k, v.Look[2], v.Look[3])
					local eye = look + CFrame.Angles(0, math.rad(turn), 0) * (Vector3.new(v.Pos[1] * k, v.Pos[2], v.Pos[3]) - look)
					left = math.min(left, room(frame * look, frame * eye, params) / (eye - look).Magnitude)
				end
				local value = left - math.abs(turn) * 0.003
				if value > bestScore then
					best, bestTurn, bestScore = left, turn, value
				end
				if left > 0.95 then
					break
				end
			end
			if shot.Else and (best < 0.95 or math.abs(bestTurn) > 45) then -- a de sempre não cabe (ou só de lado, com o braço na cara): a outra
				local left = 1
				for _, v in { shot.Else.A, shot.Else.B or shot.Else.A } do
					local look, eye = Vector3.new(v.Look[1] * k, v.Look[2], v.Look[3]), Vector3.new(v.Pos[1] * k, v.Pos[2], v.Pos[3])
					left = math.min(left, room(frame * look, frame * eye, params) / (eye - look).Magnitude)
				end
				if left - 0.1 > bestScore then
					best, bestTurn, bestScore = left, RobPose.ELSE, left - 0.1
				end
			end
			if bestTurn ~= 0 then
				side.turns[n] = bestTurn
			end
			score = math.min(score, bestScore)
			if best < side.worst then
				side.worst, side.where = best, n
			end
		end
		sides[i], scores[i] = side, score
	end
	local flip = scores[2] > scores[1] + 0.05
	return if sides[if flip then 2 else 1].worst >= S.Near then flip else nil, sides
end

-- alguém que vem atrás (segurança de loja ou polícia) já chegou perto?
local function danger(): boolean
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (root and root:IsA("BasePart")) then
		return false
	end
	for _, name in { "Guards", "Police" } do
		local folder = workspace:FindFirstChild(name)
		for _, model in if folder then folder:GetChildren() else {} do
			if model:IsA("Model") and model:GetAttribute("Chasing") == true and model:GetAttribute("Knocked") ~= true and (model:GetPivot().Position - root.Position).Magnitude <= S.Danger then
				return true
			end
		end
	end
	return false
end
RobberyScene.Danger = danger

function RobberyScene.Ask(stage: RobStage.Stage, shop: string, prompt: ProximityPrompt, kind: string?)
	local turn = RobberyRules.Films(robbed[shop] or 0, filmedAt[shop], S.Every[kind or "Register"] or 1)
	local wanted = not UI.lessMotion() and not refused[shop] and skips < S.Skips and turn and (stage.act.Live or not danger())
	local flip: boolean?, turns: { [number]: number }? = false, nil
	if wanted and stage.item then
		local fits, sides = RobberyScene.Fits(stage.act, stage.frame)
		flip, turns = fits, sides[if fits then 2 else 1].turns
		if fits then -- a cena vai junto com a câmera para o outro lado (os Shots dela já vêm trocados)
			RobStage.Mirror(stage)
			flip = false
		end
	end
	asked = if wanted and flip ~= nil then { stage = stage, shop = shop, prompt = prompt, flip = flip, turns = turns } else nil
end

function RobberyScene.Count(shop: string, filmed: boolean)
	robbed[shop] = (robbed[shop] or 0) + 1
	if filmed then
		filmedAt[shop] = robbed[shop]
	end
end

function RobberyScene.Lost(stage: RobStage.Stage, prompt: ProximityPrompt)
	if stage.filmed and PromptUI.Pressed(prompt) then
		shaky = true
	end
end

-- as vitrines: a loja escurece um pouco e os lados da tela também, para o olho ir no ladrão e no item (a cena pode ter o tom dela: Act.Grade).
-- Devolve quem desfaz
local function dim(G: any): () -> ()
	local tone = Instance.new("ColorCorrectionEffect")
	tone.Name, tone.Parent = "RobGrade", workspace.CurrentCamera
	TweenService:Create(tone, TweenInfo.new(S.Blend), { Brightness = G.Brightness, Contrast = G.Contrast, Saturation = G.Saturation }):Play()
	local gui = Instance.new("ScreenGui")
	gui.Name, gui.IgnoreGuiInset, gui.ResetOnSpawn, gui.DisplayOrder = "RobShade", true, false, -1
	for i, side in { 0, 1 } do
		local shade = Instance.new("Frame")
		shade.AnchorPoint, shade.Position, shade.Size = Vector2.new(side, 0), UDim2.fromScale(side, 0), UDim2.fromScale(0.3, 1)
		shade.BackgroundColor3, shade.BorderSizePixel, shade.BackgroundTransparency, shade.ZIndex = Color3.new(), 0, 1, i
		local fade = Instance.new("UIGradient")
		fade.Transparency = NumberSequence.new(if side == 0 then 0 else 1, if side == 0 then 1 else 0)
		fade.Parent = shade
		shade.Parent = gui
		TweenService:Create(shade, TweenInfo.new(S.Blend), { BackgroundTransparency = 1 - G.Side }):Play()
	end
	gui.Parent = player:WaitForChild("PlayerGui")
	return function()
		TweenService:Create(tone, TweenInfo.new(S.Out), { Brightness = 0, Contrast = 0, Saturation = 0 }):Play()
		for _, shade in gui:GetChildren() do
			TweenService:Create(shade, TweenInfo.new(S.Out), { BackgroundTransparency = 1 }):Play()
		end
		Debris:AddItem(tone, S.Out + 0.05)
		Debris:AddItem(gui, S.Out + 0.05)
	end
end

-- com o aparelho do hacker aberto embaixo: quanto o ladrão tem de subir na tela (de 0 a 1 da altura) para ficar entre a faixa preta e ele
local function above(): number
	local gui = player:WaitForChild("PlayerGui"):FindFirstChild("AvenidaHacker")
	local device = gui and gui:FindFirstChild("Hacker")
	if not (gui and gui:IsA("ScreenGui") and device and device:IsA("GuiObject")) or gui.AbsoluteSize.Y < 1 then
		return 0
	end
	local top = (device.AbsolutePosition.Y - gui.AbsolutePosition.Y) / gui.AbsoluteSize.Y
	return math.clamp(0.5 - (Config.Cutscenes.BarFrac + top) / 2, 0, 0.3)
end

local function film(ask: Ask)
	local stage = ask.stage
	local bright = if stage.item then dim(stage.act.Grade or S.Grade) else nil
	local humanoid = stage.character:FindFirstChildOfClass("Humanoid")
	local health = if humanoid then humanoid.Health else 0
	local params = if stage.item then sieve(stage.frame) else nil
	local up, seen = 0, os.clock()
	local skipped = false
	local function at(): (CFrame?, number?)
		local camera = workspace.CurrentCamera
		if stage.over or stage.leaving or not (camera and humanoid) or humanoid.Health < health - 0.5 or Alarm.IsActive() or danger() then
			return nil
		end
		local phase, t, clock = RobStage.Clock(stage, os.clock())
		local size = camera.ViewportSize
		local cf, fov, far = RobPose.Camera(stage.act, phase, t, stage.hold, size.X / math.max(1, size.Y), stage.beats, clock, ask.flip, ask.turns)
		cf = stage.frame * cf
		if params then
			local look = cf.Position + cf.LookVector * far
			cf += cf.LookVector * math.max(0, far - room(look, cf.Position, params))
		end
		if stage.act.Live then
			local want, now = if stage.finished then 0 else above(), os.clock()
			up += (want - up) * math.min(1, (now - seen) * 6)
			seen = now
			cf *= CFrame.Angles(-math.atan(2 * up * math.tan(math.rad(fov) / 2)), 0, 0)
		end
		return cf, fov
	end
	local function free()
		stage.filmed = false
		if bright then
			bright()
			bright = nil
		end
		if PromptUI.Holding() ~= ask.prompt then -- (ainda segurando: quem devolve os outros botões, quando o dedo sobe, é o RobHands)
			PromptFilter.Focus(nil)
		end
		PromptUI.Dock(false)
		Wayfinder.Veil(false)
		if stage.act.Live and not (skipped or stage.finished or stage.over or stage.leaving) then
			ask.last = true
			asked = ask
		end
	end
	stage.filmed = true
	Wayfinder.Veil(true)
	if not (stage.finished or stage.act.Live) then
		PromptFilter.Focus(ask.prompt)
		PromptUI.Dock(true)
	end
	local view = UI.viewport()
	local on = Cutscenes.Film(at, {
		keep = KEEP,
		blend = S.Blend,
		out = S.Out,
		lead = true, -- o primeiro roubo: o caminho de casa está nas costas dela
		-- no celular o Pular sai de cima do botão de pulo do Roblox: quem quer pular (ou largar tudo) não pula a cena sem querer (no tablet o de pulo
		-- já fica mais alto)
		high = UserInputService.TouchEnabled and math.min(view.X, view.Y) <= 500,
		skip = function()
			skipped = true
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
	if stage.finished or (not ask.last and (steady or stage.act.Live)) then
		asked = nil
		if not danger() then
			film(ask)
		elseif stage.act.Live and not stage.finished then
			ask.last = true
			asked = ask
		end
	end
end

return RobberyScene
