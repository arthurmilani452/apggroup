--[[
	RoboScene (ModuleScript em StarterPlayer > StarterPlayerScripts): as cenas do DELEGADO ROBÔ, em cima do mesmo robô que o RoboFight desenha na rua, com
	o motor de sempre (Cutscenes.Film: a câmera, as faixas e o PULAR). Tudo em Config.Robo.Look.Scenes. Só para quem está perto e livre (sem ninguém
	atrás, fora de casa e da corrida); os outros veem da rua.
	  • ENTRADA: a luz da rua pisca, a sombra cresce no asfalto, a câmera olha para o céu, ele cai, os postes balançam, ele abre os braços, acende a
	    sirene e se acerta na continência; e o nome dele, bem grande
	  • QUEDA: as molas, as três voltas da cabeça, o tombo com a chuva de notas, a peça da vez que sobe girando para a mão da pessoa, e a cabeça que
	    vai embora a pé prometendo voltar
	  • o cartão do prêmio: o dinheiro, as cinco peças e quantas faltam (some sozinho, ou com um toque)
	Menos movimento: nenhuma câmera, nem poste balançando, nem luz piscando; só o nome e o cartão.
	  RoboScene.Start()
	  RoboScene.On(): string?        - a cena que está passando ("Enter" ou "Down"), ou nil
	  RoboScene.Step(now)            - um passo (o quadro chama; a conferência também)
	  RoboScene.Card(data)           - o cartão do prêmio (o Event "Robo", Kind = "Prize")
	  RoboScene.Title(parent)        - só o letreiro
]]

local GuiService = game:GetService("GuiService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local OpeningRules = require(Shared:WaitForChild("OpeningRules"))
local RoboPose = require(Shared:WaitForChild("RoboPose"))
local RoboRules = require(Shared:WaitForChild("RoboRules"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local RoboFight = require(script.Parent:WaitForChild("RoboFight"))
local RoboModel = require(script.Parent:WaitForChild("RoboModel"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RoboScene = {}

local C = Config.Robo
local L = C.Look
local V = L.Scenes
local E, Q = RoboPose.Enter, RoboPose.Down
local Z = Config.ZoneTitle
local player = Players.LocalPlayer
local rgb = SceneKit.Color
local CENTER = Vector3.new(C.At[1], L.Road, C.At[2])
local MIDDLE = Vector2.new(0.5, 0.5)

type Scene = { Name: string, Character: Model, Until: number, Look: CFrame, Hidden: { [BasePart]: number } }
local on: Scene? = nil

function RoboScene.On(): string?
	return if on then on.Name else nil
end

---------------------------------------------------------------------
-- A câmera
---------------------------------------------------------------------

local function controls(free: boolean)
	pcall(function()
		GuiService.TouchControlsEnabled = free
	end)
	pcall(function()
		ProximityPromptService.Enabled = free
	end)
	pcall(function()
		local scripts = player:FindFirstChild("PlayerScripts")
		local module = scripts and scripts:FindFirstChild("PlayerModule")
		local keys = module and (require(module) :: any):GetControls()
		if keys then
			(if free then keys.Enable else keys.Disable)(keys)
		end
	end)
end

-- quem está com o corpo na frente da lente some, só nesta tela
local function clear(s: Scene, eye: Vector3)
	for _, p in Players:GetPlayers() do
		local character, root = SceneKit.Body(p)
		if character and root and (root.Position - eye).Magnitude < 8 then
			for _, part in character:GetDescendants() do
				if part:IsA("BasePart") then
					if s.Hidden[part] == nil then
						s.Hidden[part] = part.LocalTransparencyModifier
					end
					part.LocalTransparencyModifier = 1
				end
			end
		end
	end
end

local function close(s: Scene)
	if on ~= s then
		return
	end
	on = nil
	controls(true)
	for part, was in s.Hidden do
		part.LocalTransparencyModifier = was
	end
	local _, root = SceneKit.Body()
	local camera = Workspace.CurrentCamera
	if camera and root then
		camera.CFrame = CFrame.new(root.Position + s.Look.Position) * s.Look.Rotation -- olhando para onde olhava antes
	end
end

-- eye(t) = a câmera no segundo t; setup(tela) = o que aparece por cima; after = quando acaba, com ou sem PULAR
local function play(name: string, from: number, seconds: number, eye: (number) -> (CFrame, number), setup: (ScreenGui) -> (number) -> (), after: () -> ()): boolean
	local character, root = SceneKit.Body()
	local camera = Workspace.CurrentCamera
	if on or not (character and root and camera) or UI.lessMotion() or not SceneKit.Calm() or SceneKit.Busy() then
		return false
	end
	local now = RoboFight.Now()
	if now - from > V.Late or (root.Position - CENTER).Magnitude > V.Reach then
		return false
	end
	local s: Scene = { Name = name, Character = character, Until = from + seconds + 0.6, Look = CFrame.new(camera.CFrame.Position - root.Position) * camera.CFrame.Rotation, Hidden = {} }
	on = s
	local draw: ((number) -> ())? = nil
	local filming = Cutscenes.Film(function(): (CFrame?, number?)
		local t = RoboFight.Now() - from
		if t >= seconds or on ~= s or not draw or SceneKit.Body() ~= character then
			return nil, nil
		end
		local at, lens = eye(math.max(0, t))
		clear(s, at.Position)
		draw(t)
		local view = camera.ViewportSize
		return at, OpeningRules.Fov(lens, view.X / math.max(1, view.Y))
	end, {
		blend = 0, high = true,
		setup = function(screen: ScreenGui)
			controls(false)
			draw = setup(screen)
		end,
		done = function()
			close(s)
			after()
		end,
	})
	if not filming then
		on = nil
	end
	return filming
end

-- os quadros-chave no lugar certo: { segundo, câmera x y z, olha x y z, lente }
local function keyed(keys: { { number } }, t: number, origin: Vector3, side: number): (Vector3, Vector3, number)
	local v = OpeningRules.Curve(keys, t, 7, true)
	return origin + Vector3.new(v[1], v[2], v[3] * side), origin + Vector3.new(v[4], v[5], v[6] * side), v[7]
end

local function jolt(since: number, power: number, time: number): Vector3 -- a câmera sente a pancada
	if since < 0 or since > time then
		return Vector3.zero
	end
	local k = (1 - since / time) ^ 2 * power
	return Vector3.new(math.sin(since * 71), math.sin(since * 83 + 1), math.sin(since * 64 + 2)) * k
end

---------------------------------------------------------------------
-- O letreiro
---------------------------------------------------------------------

function RoboScene.Title(parent: Instance): Frame
	local box = UI.create("Frame", { Name = "RoboTitle", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.24), Size = UDim2.fromOffset(860, 190), Rotation = Z.Tilt, BackgroundTransparency = 1, Parent = parent })
	local fit = UI.autoScale(box)
	fit.Name = "Fit"
	local wide = math.min(860, UI.viewport().X / fit.Scale - 28)
	box.Size = UDim2.fromOffset(wide, 190)
	UI.create("TextLabel", {
		Name = "Name", Size = UDim2.new(1, 0, 0, 120), BackgroundTransparency = 1, Font = UI.TitleFont, Text = Locale.T("ROBO_NAME"), TextScaled = true, TextColor3 = Color3.fromRGB(255, 214, 84), ZIndex = 3, Parent = box,
	}, { UI.create("UIStroke", { Color = UI.Colors.Shadow, Thickness = 8 }), UI.create("UITextSizeConstraint", { MaxTextSize = 104, MinTextSize = 22 }) })
	local paper = UI.create("Frame", { Name = "Paper", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, 112), Size = UDim2.fromOffset(math.min(560, wide), 54), Rotation = -Z.Tilt * 0.6, BackgroundColor3 = rgb(Z.Paper), BorderSizePixel = 0, ZIndex = 4, Parent = box }, { UI.corner(5), UI.border(UI.Colors.Shadow, 4) })
	UI.create("TextLabel", { Name = "Joke", Position = UDim2.fromOffset(16, 4), Size = UDim2.new(1, -32, 1, -8), BackgroundTransparency = 1, Font = Enum.Font.PermanentMarker, Text = Locale.T("ROBO_JOKE"), TextScaled = true, TextColor3 = rgb(Z.Ink), ZIndex = 5, Parent = paper }, {
		UI.create("UITextSizeConstraint", { MaxTextSize = Z.Joke, MinTextSize = 22 }),
	})
	return box :: Frame
end

-- sem a cena (menos movimento, ocupado, longe da câmera): só o nome, por cima do jogo, sem travar nada
local function justTitle()
	local playerGui = player:FindFirstChild("PlayerGui")
	if not playerGui then
		return
	end
	local gui = UI.create("ScreenGui", { Name = "AvenidaRoboTitle", DisplayOrder = Z.DisplayOrder, IgnoreGuiInset = true, ResetOnSpawn = false, Parent = playerGui })
	local group = UI.create("CanvasGroup", { Name = "Group", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, GroupTransparency = 1, Parent = gui })
	RoboScene.Title(group)
	TweenService:Create(group, TweenInfo.new(Z.In), { GroupTransparency = 0 }):Play()
	task.delay(Z.In + Z.Hold, function()
		TweenService:Create(group, TweenInfo.new(Z.Out), { GroupTransparency = 1 }):Play()
		task.delay(Z.Out + 0.05, function()
			gui:Destroy()
		end)
	end)
end

---------------------------------------------------------------------
-- A entrada
---------------------------------------------------------------------

local function enter(t: RoboFight.Live)
	local _, root = SceneKit.Body()
	if not root or (root.Position - CENTER).Magnitude > V.Reach then
		return
	end
	local from = t.Since
	local filming = play("Enter", from, V.EnterTime, function(at: number): (CFrame, number)
		local eye, look, lens = keyed(V.Enter, at, CENTER, 1)
		local fall = at - E.Drop
		if fall > 0 and at < E.Land then -- na descida, a câmera vem junto com ele
			local k = fall / (E.Land - E.Drop)
			local high = E.High * (1 - k * k) + 12
			look = Vector3.new(CENTER.X, math.max(look.Y, math.min(high, look.Y + 60 * (1 - k))), CENTER.Z)
		end
		local bump = jolt(at - E.Land, 1.5, 0.7) + jolt(at - E.Bonk, 0.3, 0.3)
		return CFrame.lookAt(eye + bump, look + bump * 0.5), lens
	end, function(screen: ScreenGui)
		local box: Frame? = nil
		return function(at: number)
			local T = V.Title
			if at >= T.From and not box then
				box = RoboScene.Title(screen)
				local rest = box.Position
				box.Position = rest - UDim2.fromScale(0, 0.35)
				TweenService:Create(box, TweenInfo.new(0.34, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = rest }):Play()
			elseif box and at >= T.To then
				box.Visible = false
			end
		end
	end, function() end)
	if not filming then
		task.wait(math.max(0, V.Title.From - (RoboFight.Now() - from)))
		if RoboFight.Live() == t and t.Phase == "enter" then
			justTitle()
		end
	end
end

---------------------------------------------------------------------
-- A queda
---------------------------------------------------------------------

local function down(t: RoboFight.Live)
	local from = t.Since
	local origin = Vector3.new(t.X, L.Road, t.Z)
	local side = if t.Z > 0 then -1 else 1 -- a câmera fica do lado da rua que tem mais espaço
	play("Down", from, V.DownTime, function(at: number): (CFrame, number)
		local eye, look, lens = keyed(V.Down, at, origin, side)
		local k = math.clamp((at - Q.Pop - 0.5) / 0.9, 0, 1)
		if k > 0 then -- a cabeça vai embora: a câmera acompanha
			look = look:Lerp(RoboModel.Spot(t.Body, "Cabeca", 0, 19, 0), k * k * (3 - 2 * k))
		end
		local bump = jolt(at - Q.Land, 1, 0.6)
		return CFrame.lookAt(eye + bump, look + bump * 0.5), lens
	end, function(_: ScreenGui)
		return function(_: number) end
	end, function() end)
end

---------------------------------------------------------------------
-- A peça que sobe para a mão
---------------------------------------------------------------------

type Flight = { Set: RoboModel.Set, From: Vector3, At: number, Shone: boolean }
local flight: Flight? = nil
local FLY, KEEP = 1.7, 0.9 -- (s) do peito dele até a mão, e quanto fica nela

local function stepFlight()
	local f = flight
	if not f then
		return
	end
	local t = os.clock() - f.At
	local character, root = SceneKit.Body()
	if t > FLY + KEEP or not (character and root) then
		flight = nil
		f.Set.Home:Destroy()
		return
	end
	if t < 0 then
		return
	end
	local hand = character:FindFirstChild("RightHand") or character:FindFirstChild("Right Arm")
	local to = (if hand and hand:IsA("BasePart") then hand.Position else root.Position) + Vector3.new(0, 1.6, 0)
	local k = math.clamp(t / FLY, 0, 1)
	k = k * k * (3 - 2 * k)
	local at = f.From:Lerp(to, k) + Vector3.new(0, 13 * 4 * k * (1 - k) * 0.6, 0)
	RoboModel.Move(f.Set, CFrame.new(at) * CFrame.Angles(0, if SceneKit.Still() then 0.4 else t * 7, 0) * CFrame.Angles(math.rad(12), 0, 0))
	if k >= 1 and not f.Shone then
		f.Shone = true
		FX.Sound("Legendary", at, 0.6, 1.2)
		FX.Puff(CFrame.new(at) * CFrame.Angles(math.pi / 2, 0, 0), L.Spark, 1.4)
	end
end

local function send(index: number, from: Vector3, wait: number)
	if flight then
		flight.Set.Home:Destroy()
	end
	flight = { Set = RoboModel.Piece(FX.Folder(), index), From = from, At = os.clock() + wait, Shone = false }
end

---------------------------------------------------------------------
-- O cartão do prêmio
---------------------------------------------------------------------

local cardGui: ScreenGui? = nil

function RoboScene.Card(data: any): ScreenGui
	local K = L.Card
	if cardGui then
		cardGui:Destroy()
	end
	local won, have, part = data.Won == true, math.clamp(tonumber(data.Have) or 0, 0, #C.Parts), tonumber(data.Part)
	local gui = UI.create("ScreenGui", { Name = "AvenidaRoboCard", DisplayOrder = K.Order, IgnoreGuiInset = true, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui") }) :: ScreenGui
	cardGui = gui
	local card = UI.create("Frame", { Name = "Card", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.45), Size = UDim2.fromOffset(K.W, K.H), BackgroundTransparency = 1, Parent = gui })
	UI.autoScale(card)
	local tint = if won then UI.Colors.Green else UI.Colors.Orange
	Toy.Plate(card, tint, 0.8)
	Toy.Sign(card, UI.upper(Locale.T(if won then "ROBO_WIN" else "ROBO_LOST")), tint, UDim2.new(0.5, 0, 0, 0), 62, K.W - 40, 6)
	UI.label({ Name = "Money", Position = UDim2.fromOffset(0, 36), Size = UDim2.new(1, 0, 0, 46), Text = "+$" .. SceneKit.Money(tonumber(data.Money) or 0), Font = UI.TitleFont, TextColor3 = UI.Colors.Green, StrokeThickness = 4, ZIndex = 4, Parent = card })
	local ink = UI.Colors.Ink or Color3.fromRGB(44, 34, 52)
	local function line(name: string, y: number, h: number, text: string, color: Color3, stroke: number)
		UI.label({ Name = name, Position = UDim2.fromOffset(20, y), Size = UDim2.new(1, -40, 0, h), Text = text, Font = UI.TitleFont, TextColor3 = color, StrokeThickness = stroke, ZIndex = 4, Parent = card })
	end
	local row = #C.Parts * K.Slot + (#C.Parts - 1) * K.Gap
	for i, name in C.Parts do
		local got, new = i <= have, i == part
		local slot = UI.create("Frame", {
			Name = "Slot" .. i, AnchorPoint = MIDDLE, Position = UDim2.new(0.5, -row / 2 + (i - 1) * (K.Slot + K.Gap) + K.Slot / 2, 0, 88 + K.Slot / 2), Size = UDim2.fromOffset(K.Slot, K.Slot),
			BackgroundColor3 = if got then Color3.fromRGB(255, 236, 178) else Color3.fromRGB(214, 216, 228), ZIndex = 4, Parent = card,
		}, { UI.create("UICorner", { CornerRadius = UDim.new(1, 0) }), UI.border(if new then UI.Colors.Gold elseif got then UI.Colors.Green else Color3.fromRGB(150, 154, 174), if new then 5 else 3) })
		RoboModel.Picture(slot, i, { AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.98, 0.98), ZIndex = 5 }, got)
		slot:SetAttribute("Part", name)
		if new and not SceneKit.Still() then -- a peça nova cai no lugar dela
			local grow = UI.create("UIScale", { Scale = 0, Parent = slot })
			TweenService:Create(grow, TweenInfo.new(0.5, Enum.EasingStyle.Back, Enum.EasingDirection.Out, 0, false, 0.45), { Scale = 1 }):Play()
			task.delay(0.6, function()
				if gui.Parent then
					FX.Sound("LevelUp", nil, 0.6)
				end
			end)
		end
	end
	local left = #C.Parts - have
	local now = RoboFight.Now()
	local again = RoboRules.Board(now) == "today"
	local big, small: string? = nil :: any, nil
	if left == 0 then
		big = Locale.T("ROBO_DONE")
		small = Locale.T(if again then "ROBO_RETRY" else "ROBO_NEXT_WEEK")
	else
		big = if left == 1 then Locale.T("ROBO_LEFT_ONE") else Locale.T("ROBO_LEFT", { count = left })
		if part then
			small = Locale.T("ROBO_PIECE", { part = Locale.T("ROBO_PART_" .. C.Parts[part]) })
		elseif won then
			small = Locale.T("ROBO_TODAY")
		else
			small = Locale.T(if again then "ROBO_RETRY" else "ROBO_NEXT_WEEK")
		end
	end
	line("Left", 88 + K.Slot + 8, 32, big, if left <= 1 then UI.Colors.Gold else UI.Colors.White, 3.5)
	line("Note", 88 + K.Slot + 40, 24, if data.Top == true then Locale.T("ROBO_TOP") else small :: string, ink, 0)
	local gone = false
	local function shut()
		if not gone then
			gone = true
			if cardGui == gui then
				cardGui = nil
			end
			TweenService:Create(card, TweenInfo.new(if SceneKit.Still() then 0 else 0.22, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.fromScale(0.5, -0.4) }):Play()
			task.delay(0.25, function()
				gui:Destroy()
			end)
		end
	end
	UI.create("TextButton", { Name = "Close", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Text = "", ZIndex = 10, Parent = card }).Activated:Connect(shut)
	if not SceneKit.Still() then
		card.Position = UDim2.fromScale(0.5, -0.4)
		TweenService:Create(card, TweenInfo.new(0.4, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = UDim2.fromScale(0.5, 0.45) }):Play()
	end
	FX.Sound(if won then "Heist" else "UiOpen", nil, 0.6)
	task.delay(K.Hold, shut)
	return gui
end

local function prize(data: any)
	local t = RoboFight.Live()
	local won = data.Won == true
	-- o prêmio chega um instante antes de esta tela ler que ele caiu (ou foi embora): espera a cena começar
	local limit = RoboFight.Now() + 1
	while t and t.Phase == "fight" and RoboFight.Now() < limit do
		task.wait()
	end
	local from = if t then t.Since else RoboFight.Now()
	local part = tonumber(data.Part)
	if won and t and part then
		local chest = Vector3.new(t.X, L.Road + 3, t.Z) + Vector3.new(12, 0, 0) -- ele cai de costas para longe da praça: o peito fica ali
		send(part, chest, math.max(0, Q.Land + 0.35 - (RoboFight.Now() - from)))
	end
	-- o cartão espera a cena acabar (ou o PULAR)
	local least = if won then (if part then Q.Land + 2.1 else Q.Land + 0.6) else 1.6
	local last = RoboFight.Now() + 12
	while RoboFight.Now() < last and (RoboFight.Now() - from < least or on ~= nil or Cutscenes.Busy()) do
		if on == nil and won and RoboFight.Now() - from > 0.6 and RoboFight.Now() - from < least and not flight then
			break -- pulou a cena e não tem peça voando: já pode
		end
		task.wait(0.1)
	end
	RoboScene.Card(data)
end

---------------------------------------------------------------------
-- A rua: a luz que pisca, os postes que balançam e o balão da cabeça
---------------------------------------------------------------------

local tint: ColorCorrectionEffect? = nil

local function flicker(t: RoboFight.Live?, now: number)
	local since = if t and t.Phase == "enter" then now - t.Since else math.huge
	local eye = Workspace.CurrentCamera
	local dark = 0
	if since > 0.05 and since < E.Land and not SceneKit.Still() and eye and (eye.CFrame.Position - CENTER).Magnitude < 260 then
		local W = L.Warm
		local beat = math.noise(since * W.Beat, 3.7) + 0.5 * math.sin(since * W.Beat * 2)
		dark = W.Bright * (if beat > 0 then 1 else 0.25)
	end
	if dark > 0 and not tint then
		tint = UI.create("ColorCorrectionEffect", { Name = "RoboWarm", Parent = Lighting }) :: ColorCorrectionEffect
	end
	local effect = tint
	if effect then
		if dark == 0 then
			effect:Destroy()
			tint = nil
		else
			effect.Brightness = -dark
			effect.Saturation = -dark
		end
	end
end

type Lamp = { Parts: { BasePart }, Rest: { CFrame }, Foot: Vector3, Out: Vector3, Late: number }
local lamps: { Lamp }? = nil
local swung = -math.huge

local function gatherLamps(): { Lamp }
	local list: { Lamp } = {}
	local map = Workspace:FindFirstChild("Map")
	for _, d in if map then map:GetDescendants() else {} do
		if d.Name == "StreetLamp" and d:IsA("Model") then
			local box, size = d:GetBoundingBox()
			local out = Vector3.new(box.Position.X - CENTER.X, 0, box.Position.Z - CENTER.Z)
			if out.Magnitude < L.Lamps.Reach then
				local lamp: Lamp = { Parts = {}, Rest = {}, Foot = box.Position, Out = out.Unit, Late = out.Magnitude / 90 }
				local tall = 0
				for _, part in d:GetDescendants() do
					if part:IsA("BasePart") then
						table.insert(lamp.Parts, part)
						table.insert(lamp.Rest, part.CFrame)
						if part.Size.Magnitude > tall then -- o cano: o pé dele é a dobradiça
							tall = part.Size.Magnitude
							lamp.Foot = Vector3.new(part.Position.X, box.Position.Y - size.Y / 2, part.Position.Z)
						end
					end
				end
				table.insert(list, lamp)
			end
		end
	end
	return list
end

local function sway(now: number)
	local G = L.Lamps
	local since = now - RoboFight.Quake
	if since >= 0 and since < G.Time and swung ~= RoboFight.Quake and not SceneKit.Still() then
		if not lamps then
			lamps = gatherLamps()
		end
		for _, lamp in lamps :: { Lamp } do
			local t = since - lamp.Late
			local k = if t > 0 then math.sin(t * G.Beat) * math.exp(-t * 2.6) * (1 - math.max(0, since / G.Time) ^ 4) else 0
			local turn = CFrame.new(lamp.Foot) * CFrame.fromAxisAngle(Vector3.yAxis:Cross(lamp.Out), math.rad(G.Angle) * k) * CFrame.new(-lamp.Foot)
			local frames = {}
			for i, rest in lamp.Rest do
				frames[i] = turn * rest
			end
			Workspace:BulkMoveTo(lamp.Parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
		end
	elseif lamps and since >= G.Time then
		for _, lamp in lamps do -- volta exatamente para onde estava
			Workspace:BulkMoveTo(lamp.Parts, lamp.Rest, Enum.BulkMoveMode.FireCFrameChanged)
		end
		lamps = nil
		swung = RoboFight.Quake
	end
end

type Balloon = { Part: BasePart, Gui: BillboardGui }
local balloon: Balloon? = nil

local function promise(t: RoboFight.Live?, now: number)
	local since = if t and t.Phase == "down" then now - t.Since else -1
	local seconds = if t then RoboPose.Trip(t.Exit) else 0
	local show = t ~= nil and since > Q.Ground and since < Q.Walk + seconds + Q.Dive * 0.4
	if not show then
		if balloon then
			balloon.Part:Destroy()
			balloon.Gui:Destroy()
			balloon = nil
		end
		return
	end
	local b = balloon
	if not b then
		local part = FX.Block(FX.Folder(), Vector3.one * 0.2, { 255, 255, 255 })
		part.Transparency = 1
		local scale = UI.currentScale()
		local gui = UI.create("BillboardGui", { Name = "AvenidaRoboBalao", AlwaysOnTop = true, LightInfluence = 0, ResetOnSpawn = false, MaxDistance = L.Near, Size = UDim2.fromOffset(330 * scale, 78 * scale), StudsOffsetWorldSpace = Vector3.new(0, 1.2, 0), SizeOffset = Vector2.new(0, 0.5), Adornee = part, Parent = player:WaitForChild("PlayerGui") })
		local tail = UI.create("Frame", { Name = "Tail", AnchorPoint = MIDDLE, Position = UDim2.new(0.5, 0, 1, -18 * scale), Size = UDim2.fromOffset(20 * scale, 20 * scale), Rotation = 45, BackgroundColor3 = Color3.new(1, 1, 1), BorderSizePixel = 0, ZIndex = 1, Parent = gui }, { UI.border(UI.Colors.Shadow, 3) })
		tail.ZIndex = 1
		local plate = UI.create("Frame", { Name = "Plate", Size = UDim2.new(1, -8, 1, -20 * scale), Position = UDim2.fromOffset(4, 2), BackgroundColor3 = Color3.new(1, 1, 1), BorderSizePixel = 0, ZIndex = 2, Parent = gui }, { UI.corner(math.floor(20 * scale)), UI.border(UI.Colors.Shadow, 3) })
		UI.label({ Name = "Text", Position = UDim2.fromScale(0.05, 0.12), Size = UDim2.fromScale(0.9, 0.76), Text = Locale.T("ROBO_BACK"), Font = UI.TitleFont, TextColor3 = rgb(Z.Ink), StrokeThickness = 0, ZIndex = 3, Parent = plate })
		b = { Part = part, Gui = gui :: BillboardGui }
		balloon = b
	end
	(b :: Balloon).Part.CFrame = CFrame.new(RoboModel.Spot((t :: any).Body, "Cabeca", 0, 24.4, 0))
end

function RoboScene.Step(now: number)
	local s = on
	if s and (now > s.Until or not Cutscenes.Busy()) then
		close(s)
	end
	local t = RoboFight.Live()
	flicker(t, now)
	sway(now)
	promise(t, now)
	stepFlight()
end

---------------------------------------------------------------------
-- Liga
---------------------------------------------------------------------

local started = false
function RoboScene.Start()
	if started then
		return
	end
	started = true
	RoboFight.After.Enter = enter
	RoboFight.After.Down = down
	RoboFight.After.Prize = prize
	local live = RoboFight.Live()
	if live and live.Phase == "enter" then -- ele começou a cair antes de esta tela estar pronta
		task.spawn(enter, live)
	end
	local warned = false
	RunService.PreRender:Connect(function()
		local ok, err = pcall(RoboScene.Step, RoboFight.Now())
		if not ok and not warned then
			warned = true
			warn("[RoboScene]", err)
		end
	end)
end

return RoboScene
