--[[
	MalaScene (ModuleScript em StarterPlayer > StarterPlayerScripts): abrir uma mala na oficina do Zé Gazua (Config.Malas), só na tela de quem abre.
	Pede ao servidor (Remotes.Malas), que diz o que saiu e já pagou; só então a cena passa, uma por raridade: as contas de cada instante são o
	Shared/MalaActs (a mala, o Zé, o prêmio, o corpo da pessoa, a câmera, o escuro, o clarão). Aqui é só o desenho:
	  • a bancada de verdade entra na cena (MalaBench.Cut); as peças soltas, os feixes e as luzes são do MalaModel.Drawer;
	  • o corpo é o desenhado (BodyAnim.Pose), como no roubo: a raiz fica presa enquanto a cena dura e acorda onde a cena acabou, com um vigia;
	  • a câmera, as faixas e o PULAR são do Cutscenes.Film. Pulou: vai direto para o prêmio;
	  • o nome do que saiu e o dinheiro ficam numa tarjinha dentro da faixa de baixo; no fim o achado novo voa até o gancho dele, e o dinheiro para o bolso.
	Menos movimento (ou outra cena na tela): mais curta e sem piscar; a tampa abre, o prêmio sobe e a tarjinha aparece, sem câmera, escuro nem clarão.
	Cada batida procura antes um efeito do dono em ReplicatedStorage/VFX, "Mala" e o nome da batida (docs/animacoes-do-dono.md).
	  MalaScene.Open(lugar)
	  MalaScene.Busy() -> boolean
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local MalaActs = require(Shared:WaitForChild("MalaActs"))
local MalaPose = require(Shared:WaitForChild("MalaPose"))
local MalaRules = require(Shared:WaitForChild("MalaRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local MalaBench = require(script.Parent:WaitForChild("MalaBench"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local MalaPanel = require(script.Parent:WaitForChild("MalaPanel"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local RobStage = require(script.Parent:WaitForChild("RobStage"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MalaScene = {}

local M = Config.Malas
local JOINTS = {
	"Root", "Waist", "Neck", "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow", "LeftWrist",
	"RightHip", "RightKnee", "RightAnkle", "LeftHip", "LeftKnee", "LeftAnkle",
}
local GUI = "AvenidaMala"
local KEEP = { AvenidaCinema = true, [GUI] = true }
local BLEND, BACK = 0.3, 0.6 -- a câmera vai para a cena e volta (s)
local MELT = 0.3 -- o corpo sai da pose (s)
local FLY = { Find = 0.85, Money = 0.5 } -- o prêmio vai para o gancho, ou para o bolso (s)
local STAY = { Film = 1.7, Still = 2.8 } -- a tarjinha fica na tela depois da cena (s); quem pulou, ou viu a curta, tem mais tempo para ler
local NAVY, GAIN = Color3.fromHex("#20264F"), Color3.fromHex("#7CF08A")
local player = Players.LocalPlayer
local busy = false

type Actor = { character: Model, humanoid: Humanoid, root: BasePart, rig: any, limbs: { [BasePart]: boolean }, pose: { [string]: CFrame }, held: boolean }
type Stage = {
	bench: MalaBench.Bench, kind: string, prize: any, frame: CFrame, -- o quadro da cena no mundo: o meio da base da mala
	actor: Actor?, opts: any, draw: MalaModel.Drawer, folder: Folder, rig: MalaModel.Rig?, tools: { [string]: MalaModel.Rig },
	begin: number, played: number, state: any, stamp: number, over: boolean, calm: boolean, flash: Frame?, strip: Frame?, gui: ScreenGui?,
}

function MalaScene.Busy(): boolean
	return busy
end

---------------------------------------------------------------------
-- O corpo
---------------------------------------------------------------------

local function actorOf(): Actor?
	local character, root, humanoid = SceneKit.Body()
	if not (character and root and humanoid and RobStage.Can(character)) or humanoid.SeatPart or root.Anchored then
		return nil
	end
	local rig = { Stand = humanoid.HipHeight + root.Size.Y / 2, Scale = root.Size.Y / 2, Joints = BodyAnim.Links(character, JOINTS) }
	local limbs = {}
	for _, d in character:GetChildren() do
		if d:IsA("BasePart") and d ~= root then
			limbs[d] = d.CanCollide
		end
	end
	return { character = character, humanoid = humanoid, root = root, rig = rig, limbs = limbs, pose = {}, held = false }
end

local function wear(actor: Actor, frame: CFrame, body: any, weight: number)
	local pose = actor.pose -- uma só: o BodyAnim guarda a tabela e escreve de novo no passo dele
	table.clear(pose)
	for name, cf in body.Joints do
		pose[name] = cf
	end
	pose.RightWrist, pose.LeftWrist = CFrame.identity, CFrame.identity
	local C0 = actor.rig.Joints.Root.C0
	pose.Root = C0:Inverse() * actor.root.CFrame:ToObjectSpace(frame * body.Root) * C0 * body.Joints.Root
	BodyAnim.Pose(actor.character, pose, weight)
	for limb in actor.limbs do
		if limb.CanCollide then
			limb.CanCollide = false
		end
	end
end

local function hold(actor: Actor)
	actor.held = true
	actor.root.Anchored = true
end

-- solta o corpo: a raiz acorda onde a cena acabou (`at`, se vier) e a pose derrete
local function free(actor: Actor, frame: CFrame, body: any)
	if not actor.held then
		return
	end
	actor.held = false
	local root, character = actor.root, actor.character
	local function done()
		BodyAnim.Pose(character, nil)
		if root.Parent then
			root.Anchored = false
		end
		for limb, solid in actor.limbs do
			if limb.Parent then
				limb.CanCollide = solid
			end
		end
	end
	if not (body and root.Parent and actor.humanoid.Health > 0) then
		done()
		return
	end
	local place = frame * body.Root
	local look = place.LookVector * Vector3.new(1, 0, 1)
	local floor = (frame * Vector3.new(0, -MalaPose.Top, 0)).Y + actor.rig.Stand
	local spot = Vector3.new(place.X, floor, place.Z)
	root.CFrame = CFrame.lookAt(spot, spot + (if look.Magnitude > 0.05 then look.Unit else root.CFrame.LookVector))
	local since = os.clock()
	local link: RBXScriptConnection
	link = RunService.PreSimulation:Connect(function()
		local u = (os.clock() - since) / MELT
		local ok = u < 1 and character.Parent ~= nil and pcall(wear, actor, frame, body, 1 - MalaPose.Smooth(u))
		if not ok then
			link:Disconnect()
			done()
		end
	end)
end

---------------------------------------------------------------------
-- A tarjinha do que saiu
---------------------------------------------------------------------

local function money(n: number): string
	return if n < 1e6 then "+$" .. PanelKit.Full(n) else "+" .. PanelKit.Money(n)
end

-- pequena, dentro da faixa preta de baixo: a figurinha, o nome e o dinheiro. Sem as faixas (a cena curta, o PULAR) ela fica mais no alto, livre dos
-- botões do jogo; com a tela em pé, logo acima da faixa: o PULAR ocupa o canto
local function strip(stage: any)
	if stage.strip then
		return
	end
	local prize = stage.prize
	local find: string? = prize.Find
	local camera = workspace.CurrentCamera
	local view = if camera then camera.ViewportSize else Vector2.new(1280, 720)
	local bar = view.Y * Config.Cutscenes.BarFrac
	local upright = view.X < view.Y
	local h = math.floor(math.clamp(bar * 0.84, 24, view.X * 0.92 / 13)) -- o nome mais comprido e o maior dinheiro dão umas 13 alturas
	local gui = UI.create("ScreenGui", { Name = GUI, ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = Config.Cutscenes.DisplayOrder + 1, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui") })
	local host = UI.create("Frame", {
		Name = "MalaPrize", AnchorPoint = Vector2.new(0.5, 0.5), Position = if stage.over or stage.calm then UDim2.fromScale(0.5, 0.79) else UDim2.new(0.5, 0, 1, if upright then -bar - h * 0.7 else -bar / 2), Size = UDim2.fromOffset(0, h),
		AutomaticSize = Enum.AutomaticSize.X, BackgroundColor3 = NAVY, BorderSizePixel = 0, Skin = false, ZIndex = 2, Parent = gui,
	}, {
		UI.corner(h / 2), UI.border(MalaPanel.Tint[stage.kind], math.max(2, h * 0.09)),
		UI.create("UIPadding", { PaddingLeft = UDim.new(0, h * 0.35), PaddingRight = UDim.new(0, h * 0.55) }),
		UI.create("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, VerticalAlignment = Enum.VerticalAlignment.Center, SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, h * 0.3) }),
	})
	MalaModel.Picture(host, if find then "Achado" .. find else "Mala" .. stage.kind, { Size = UDim2.fromOffset(h * 1.15, h * 1.15), LayoutOrder = 1, ZIndex = 4 })
	local function text(name: string, words: string, color: Color3, order: number)
		UI.level(UI.create("TextLabel", {
			Name = name, AutomaticSize = Enum.AutomaticSize.X, Size = UDim2.new(0, 0, 1, 0), BackgroundTransparency = 1, Font = UI.TitleFont, Text = words, TextSize = math.floor(h * 0.6), TextColor3 = color, Skin = false, LayoutOrder = order, ZIndex = 4, Parent = host,
		}))
	end
	-- (a letra dos títulos fica alta na linha: o UI.level a põe no meio)
	text("Prize", Locale.T(if find then "ACHADO_" .. find else "MALA_NAME_" .. stage.kind), UI.Colors.White, 2)
	text("Money", money(prize.Money + prize.Extra), GAIN, 3)
	stage.gui, stage.strip = gui, host
	if not UI.lessMotion() then
		UI.popIn(host)
	end
end

-- a cena acabou: as faixas saem, a tarjinha sobe um pouco (longe dos botões do jogo), dá tempo de ler e some
local function dismiss(stage: any, seconds: number)
	local host, gui = stage.strip, stage.gui
	if host and host.Parent and not stage.calm and not UI.lessMotion() then
		TweenService:Create(host, TweenInfo.new(0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = UDim2.fromScale(0.5, 0.79) }):Play()
	end
	task.delay(seconds, function()
		if host and host.Parent then
			UI.popOut(host, 0.2)
		end
		task.delay(0.3, function()
			if gui then
				gui:Destroy()
			end
		end)
	end)
end

---------------------------------------------------------------------
-- Um quadro da cena
---------------------------------------------------------------------

-- o prêmio: a base dele em `at` (no quadro da cena), com o tamanho da cena vezes `k`
local function prizeAt(stage: Stage, at: CFrame, k: number): (CFrame, number)
	local rig = stage.rig :: MalaModel.Rig
	local scale = MalaActs.Big[stage.kind] / math.max(rig.Size.X, rig.Size.Y, rig.Size.Z) * k
	return stage.frame * at * CFrame.new(-Vector3.new(rig.Middle.X, rig.Middle.Y - rig.Size.Y / 2, rig.Middle.Z) * scale), scale
end

-- o instante de agora; a bancada e a câmera pedem no mesmo quadro: a conta é uma só
local function current(stage: Stage): any
	local now = os.clock()
	if stage.over then
		return nil
	elseif not stage.state or now - stage.stamp > 0.004 then
		local t = now - stage.begin
		if stage.calm then
			stage.state = if t < MalaActs.CalmLength then MalaActs.Calm(stage.kind, t) else nil
		else
			stage.state = if t < MalaActs.Length[stage.kind] then MalaActs.At(stage.kind, t, stage.opts) else nil
		end
		stage.stamp = now
	end
	return stage.state
end

local function render(stage: Stage, s: any)
	local t, drawer = stage.stamp - stage.begin, stage.draw
	local shown = {}
	for _, p in if s.Draw then s.Draw.Parts else {} do
		if p.Tool then -- uma ferramenta que o Zé largou
			local rig = stage.tools[p.Tool] or MalaModel.New(p.Tool, stage.folder)
			if rig then
				stage.tools[p.Tool], shown[p.Tool] = rig, true
				MalaModel.Put(rig, stage.frame * p.At)
			end
		else
			drawer.Part(p.Shape, p.At, p.Size, p.Color, p.Material, p.Alpha)
		end
	end
	for name, rig in stage.tools do
		if not shown[name] then
			MalaModel.Put(rig, CFrame.new(0, 4000, 0))
		end
	end
	if s.Draw then
		for _, b in s.Draw.Shafts do
			drawer.Shaft(b[1], b[2], b[3], b[4], b[5], b[6], b[7])
		end
		for _, l in s.Draw.Lamps do
			drawer.Lamp(l[1], l[2], l[3], l[4])
		end
	end
	drawer.Done()
	if stage.rig then
		if s.Prize and s.PrizeScale > 0.04 then
			local at, k = prizeAt(stage, s.Prize, s.PrizeScale)
			MalaModel.Put(stage.rig, at, nil, k)
		else
			MalaModel.Put(stage.rig, CFrame.new(0, 4000, 0))
		end
	end
	MalaModel.Flush()
	if stage.calm then
		return
	end
	HomeInside.Dim(s.Dim)
	if stage.flash then
		stage.flash.BackgroundTransparency = 1 - 0.9 * math.clamp(s.Glare, 0, 1)
		stage.flash.BackgroundColor3 = MalaModel.Color(if s.Tint ~= 0 then s.Tint else 0xFFFFFF):Lerp(Color3.new(1, 1, 1), 0.55)
	end
	if stage.actor and s.Body then
		wear(stage.actor, stage.frame, s.Body, math.clamp(t / 0.12, 0, 1))
	end
	local beats = MalaActs.Beats[stage.kind]
	while beats[stage.played + 1] and beats[stage.played + 1][1] <= t do
		stage.played += 1
		local name = beats[stage.played][2]
		FX.Template("Mala" .. name, stage.frame)
		for _, sound in MalaActs.Sounds[name] or {} do
			FX.Sound(sound[1], stage.frame.Position, sound[2], sound[3])
		end
	end
	if t >= MalaActs.Grab[stage.kind] + 0.1 then
		strip(stage)
	end
end

---------------------------------------------------------------------
-- O fim: a bancada volta ao serviço e o prêmio vai para o lugar dele
---------------------------------------------------------------------

local function twinkle(stage: Stage, at: Vector3, u: number, color: number)
	for i = 1, 7 do
		local a = i / 7 * 2 * math.pi
		local far = 0.35 + 0.95 * MalaPose.Smooth(math.min(1, u * 1.4))
		stage.draw.Part("Ball", CFrame.new(at + Vector3.new(math.cos(a) * far, math.sin(a) * far, -0.35)), Vector3.one * 0.2 * (1 - u), color, "Neon")
	end
end

local function fly(stage: Stage, from: CFrame, k: number, dim: number)
	local rig = stage.rig
	local find: string? = stage.prize.Find
	local bench, frame = stage.bench, stage.frame
	local to, small = nil :: CFrame?, k * 0.2
	if rig and find then
		local at, size = MalaBench.Hung(rig, find)
		to, small = bench.Frame * at, size
	end
	local time = if find then FLY.Find else FLY.Money
	local root = stage.actor and stage.actor.root
	local begin, landed = os.clock(), false
	local color = MalaActs.Light[stage.kind]
	while bench.Folder.Parent do
		local age = os.clock() - begin
		HomeInside.Dim(dim * (1 - math.min(1, age / 0.5)))
		local u = math.min(1, age / time)
		if u < 1 then
			local w = MalaPose.Smooth(u)
			local goal = to or CFrame.new(if root and root.Parent then root.Position + Vector3.new(0, 0.6, 0) else from.Position)
			if rig then
				local spin = from.Rotation:Lerp(goal.Rotation, w) * CFrame.Angles(0, if find then 2 * math.pi * w else 0, 0)
				local spot = from.Position:Lerp(goal.Position, w) + Vector3.new(0, (if find then 1.5 else 0.7) * math.sin(math.pi * u), 0)
				MalaModel.Put(rig, CFrame.new(spot) * spin, nil, k + (small - k) * w)
			end
		elseif not landed then
			landed = true
			if rig then
				MalaModel.Put(rig, CFrame.new(0, 4000, 0))
			end
			if find then
				MalaBench.Reveal(find)
				FX.Sound("Grab_Raro", (bench.Frame * MalaPose.Hook(MalaRules.Hook[find])).Position, 0.8, 1.25)
			elseif root and root.Parent then
				Juice.MoneyPop(root, money(stage.prize.Money + stage.prize.Extra), UI.Colors.Green)
				FX.Sound("Tchaching", root.Position, 0.8)
			end
		end
		local after = age - time
		if landed and find and after < 0.45 then
			twinkle(stage, frame:PointToObjectSpace((bench.Frame * MalaPose.Hook(MalaRules.Hook[find])).Position), after / 0.45, color)
		elseif landed and age > 0.5 and (not find or after >= 0.45) then
			break
		end
		stage.draw.Done()
		MalaModel.Flush()
		RunService.PreRender:Wait()
	end
end

local function finish(stage: Stage, skipped: boolean)
	if stage.over then
		return
	end
	stage.over = true
	local kind, prize = stage.kind, stage.prize
	local last = if stage.calm then MalaActs.Calm(kind, MalaActs.CalmLength) else MalaActs.At(kind, MalaActs.Length[kind], stage.opts)
	if stage.actor then
		free(stage.actor, stage.frame, last.Body)
	end
	local here = MalaBench.Now() == stage.bench
	if skipped then -- os sons que ainda viriam se resumem ao do prêmio
		FX.Sound(if kind == "Lendaria" then "Grab_Lendario" else "Grab_Raro", stage.frame.Position)
	end
	local ok, err = pcall(function()
		strip(stage)
		dismiss(stage, (if stage.calm or skipped then STAY.Still else STAY.Film) + (if prize.All then 2.5 else 0)) -- os oito: a festa cabe inteira
		MalaBench.Cut(nil)
		if not here then
			return
		end
		FX.Puff(stage.frame * CFrame.new(0, 0.6, 0) * CFrame.Angles(math.pi / 2, 0, 0), {
			Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 12, Life = 0.7, Speed = 5, Spread = 70, Size = { 0.9, 2 }, Alpha = 0.35, Color = { 255, 246, 226 }, Glow = 0, Rise = 1, Drag = 3,
		})
		if stage.calm then
			if prize.Find then
				MalaBench.Reveal(prize.Find)
			end
		elseif stage.rig then
			local at, k = prizeAt(stage, last.Prize, last.PrizeScale)
			fly(stage, at, k, last.Dim)
		end
	end)
	if not ok then
		warn("[MalaScene] o fim da cena falhou:", err)
	end
	HomeInside.Dim(0)
	stage.draw.Drop()
	stage.folder:Destroy()
	if prize.Find then
		MalaBench.Reveal(prize.Find) -- (já apareceu: não faz nada)
	end
	busy = false
	-- o que mais ela trouxe, num aviso do canto
	if prize.All then
		PanelKit.Toast("MALA_ALL", "good")
		if stage.gui and stage.gui.Parent then
			Juice.Confetti(stage.gui)
		end
		FX.Sound("Legendary")
	elseif prize.Find then
		PanelKit.Toast("MALA_NEW", "good", { have = MalaRules.Count(MalaRules.Decode(stage.bench.Plot:GetAttribute("Malas")).Found), all = #M.Finds })
	elseif prize.Rich then
		PanelKit.Toast("MALA_RICH", "good", { n = math.floor(M.Twice * 100 + 0.5) })
	end
end

---------------------------------------------------------------------
-- Abrir
---------------------------------------------------------------------

local function play(bench: MalaBench.Bench, scene: MalaBench.Scene, kind: string, prize: any)
	local still = UI.lessMotion()
	local folder = Instance.new("Folder")
	folder.Name = "AvenidaMalaCena"
	folder.Parent = workspace
	local frame = bench.Frame * MalaPose.Slot(if still then scene.Slot else 2)
	local stage: Stage = {
		bench = bench, kind = kind, prize = prize, frame = frame, actor = nil, opts = nil, draw = MalaModel.Drawer(folder, frame, not SceneKit.Low()), folder = folder,
		rig = MalaModel.New(if prize.Find then "Achado" .. prize.Find else "MalaBolada", folder), tools = {},
		begin = os.clock(), played = 0, state = nil, stamp = 0, over = false, calm = still, flash = nil, strip = nil, gui = nil,
	}
	local actor = if still then nil else actorOf()
	local camera = workspace.CurrentCamera
	local view = if camera then camera.ViewportSize else Vector2.new(16, 9)
	local rig: any = nil
	if actor then
		rig = actor.rig
		rig.Item = if stage.rig then stage.rig.Size * (MalaActs.Big[kind] / math.max(stage.rig.Size.X, stage.rig.Size.Y, stage.rig.Size.Z)) else Vector3.one
	end
	stage.opts = {
		Slot = scene.Slot, Rig = rig, Home = if actor then frame:ToObjectSpace(actor.root.CFrame * CFrame.new(0, -actor.rig.Stand, 0)) else nil,
		Aspect = view.X / math.max(1, view.Y), Low = SceneKit.Low(), Prize = if rig then rig.Item else Vector3.one,
	}
	stage.actor = actor
	scene.Hide = prize.Find
	scene.Frame = function()
		return current(stage)
	end
	MalaBench.Cut(scene)
	-- o vigia: aconteça o que acontecer, a pessoa anda e a bancada volta
	task.delay(MalaActs.Length[kind] + 3, finish, stage, true)

	local skipped = false
	local filmed = false
	if not still then
		stage.begin = os.clock()
		if actor then
			hold(actor)
		end
		filmed = Cutscenes.Film(function(): (CFrame?, number?)
			local s = if MalaBench.Now() == bench and (not actor or (actor.humanoid.Health > 0 and actor.root.Parent ~= nil)) then current(stage) else nil
			if not s then
				return nil
			end
			render(stage, s)
			return frame * s.Camera, s.Fov
		end, {
			blend = BLEND, out = BACK, keep = KEEP,
			setup = function(screen: ScreenGui)
				stage.flash = UI.create("Frame", { Name = "Flash", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, BorderSizePixel = 0, Skin = false, ZIndex = 0, Parent = screen })
			end,
			skip = function()
				skipped = true
			end,
			done = function()
				task.spawn(finish, stage, skipped)
			end,
		})
	end
	if not filmed then -- sem câmera (menos movimento, ou outra cena na tela): a mala abre no lugar dela
		if actor then
			free(actor, frame, nil)
			stage.actor = nil
		end
		if not still then
			stage.frame, stage.calm, stage.state = bench.Frame * MalaPose.Slot(scene.Slot), true, nil
			stage.draw.Move(stage.frame)
		end
		stage.begin = os.clock()
		FX.Sound("Gaveta", stage.frame.Position)
		while not stage.over do
			local s = current(stage)
			if not s or MalaBench.Now() ~= bench then
				break
			end
			render(stage, s)
			RunService.PreRender:Wait()
		end
		finish(stage, true)
	end
end

function MalaScene.Open(slot: number)
	local bench = MalaBench.Now()
	local case = bench and bench.cases[slot]
	if busy or not bench or not case or bench.raid then
		return
	end
	busy = true
	local kind = case.kind
	local scene: MalaBench.Scene = { Slot = slot, Hide = nil, Frame = function()
		return nil -- até a resposta chegar, tudo como estava
	end }
	MalaBench.Cut(scene)
	local ok, done, answer = pcall(function()
		return ReplicatedStorage.Remotes.Malas:InvokeServer(slot)
	end)
	if not (ok and done == true and type(answer) == "table") then
		busy = false
		MalaBench.Cut(nil)
		if type(answer) == "string" then
			PanelKit.Toast(answer, "bad")
		end
		return
	end
	if MalaBench.Now() ~= bench then -- saiu de casa enquanto a resposta vinha: já está pago, e a tarjinha diz o quê
		busy = false
		local note = { kind = kind, prize = answer, calm = true }
		strip(note)
		dismiss(note, STAY.Still)
		return
	end
	local fine, err = pcall(play, bench, scene, kind, answer)
	if not fine then
		warn("[MalaScene]", err)
		busy = false
		HomeInside.Dim(0)
		MalaBench.Cut(nil)
	end
end

return MalaScene
