--[[
	Alarm (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Alarme da invasão, só para o dono (Remotes.Alarm: active, invaderName?, plotIndex?, roubo?): faixa vermelha pulsando no topo
	("<nome> está invadindo sua casa!"), uma seta no mundo (Beam) do jogador até a porta da base, "soco" de FOV e
	tremida pequena. Nunca muda o tipo da câmera nem tira o controle. (false) esconde tudo; some sozinho depois de
	Config.AlarmBanner.Timeout s se o servidor não mandar o fim.
	roubo = { Id, Horn, Floor? }: tem gente lá dentro roubando (Config.HomeAlarm). A faixa vira "ESTÃO ROUBANDO SUA CASA!" com a foto de quem é, a beirada da tela
	pulsa vermelha (ShopAlarmEdge) enquanto a pessoa está lá, no máximo Edge s, e a buzina toca (HomeSiren; Horn = false: só o toque baixo). No meio de uma
	cena do dono (o título, um cineminha, os quadrinhos) nada disso aparece nem toca: espera a cena acabar e, se o ladrão ainda estiver lá, aí sim.
	  • Alarm.Start(screenGui, onVisible)  - onVisible(visible, height) avisa o ClientMain para descer os avisos. A tela é a dos avisos, em cima das janelas
	  • Alarm.SetTop(px)                   - onde a faixa fica (o cronômetro da corrida e a vida do robô moram no alto também)
	  • Alarm.IsActive()                   - true enquanto há alarme (as cutscenes não rodam nessa hora)
	  • Alarm.Waiting()                    - estão roubando a casa e a faixa espera a cena acabar: a tela que só fecha quando a pessoa quer (a SENHA DO DIA) sai
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local FX = require(script.Parent:WaitForChild("FX"))

local Alarm = {}

local A = Config.AlarmBanner
local H = Config.HomeAlarm
local GRACE = 1 -- s: o aviso pode chegar antes de o terreno dizer quem está lá dentro
local C = UI.Colors
local player = Players.LocalPlayer

local banner: Frame? = nil
local bannerLabel: TextLabel? = nil
local pulseTween: Tween? = nil
local beam: Beam? = nil
local beamAttachment: Attachment? = nil
local onVisible: ((boolean, number) -> ())? = nil
local active = false
local token = 0 -- cada ligar/desligar muda o número; o tempo limite antigo não desliga um alarme novo
local plotIndexNow: number? = nil
local lastPunch = -1e9
type Robbery = { Name: string?, Index: number, Id: number, Horn: boolean, At: number, Floor: number? } -- Floor = o andar de cima em que o ladrão está (Shared/FloorBook)
local robPane: Frame? = nil -- a foto e os dois escritos do roubo, no lugar do texto da faixa
local robbery: Robbery? = nil -- o roubo que está na faixa
local waiting: Robbery? = nil -- o que espera a cena do dono acabar
local tall = A.BannerH -- a altura da faixa agora (a do roubo é maior: cabe a foto e o nome)
local topNow = UI.TOP_INSET + Config.UI.Toast.Margin

-- a sirene e a beirada da tela: pedidas só na hora do roubo (as cenas carregam o Alarm só para saber se há alarme)
local function siren(): any
	return require(script.Parent:WaitForChild("HomeSiren"))
end

local function edge(): any
	return require(script.Parent:WaitForChild("ShopAlarmEdge"))
end

local function plotAt(index: number?): Instance?
	local plots = workspace:FindFirstChild("Plots")
	return if plots and index then plots:FindFirstChild("Plot" .. index) else nil
end

-- o ladrão ainda está lá dentro? (quem diz é o servidor, no terreno)
local function robberIn(one: Robbery): boolean
	local plot = plotAt(one.Index)
	return os.clock() - one.At < GRACE or (plot ~= nil and plot:GetAttribute("Robber") ~= nil)
end

-- o dono está dentro de uma cena? (o ScreenTurn usa o Alarm: só dá para pedir ele aqui dentro)
local function inScene(): boolean
	local ok, busy = pcall(function()
		return (require(script.Parent:WaitForChild("ScreenTurn")) :: any).Busy()
	end)
	return ok and (busy.Title or busy.Cinema or busy.Comic) == true
end

local function clearBeam()
	if beam then
		beam:Destroy()
		beam = nil
	end
	if beamAttachment then
		beamAttachment:Destroy()
		beamAttachment = nil
	end
end

-- seta no mundo: Beam do jogador até o attachment Door (ou Sign) do terreno
local function buildBeam()
	clearBeam()
	local index = plotIndexNow
	if index and player:GetAttribute("HomeIn") == index then
		return -- já está em casa: o salão fica longe da porta da rua, e a seta atravessaria o chão
	end
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local plot = plotAt(index)
	local anchors = plot and plot:FindFirstChild("Anchors")
	local target = anchors and (anchors:FindFirstChild("Door") or anchors:FindFirstChild("Sign"))
	if not (root and root:IsA("BasePart") and target and target:IsA("Attachment")) then
		return
	end
	local a0 = Instance.new("Attachment")
	a0.Name = "AlarmBeamA"
	a0.Parent = root
	local b = Instance.new("Beam")
	b.Name = "AlarmBeam"
	b.Attachment0 = a0
	b.Attachment1 = target
	b.Width0 = A.BeamWidth
	b.Width1 = A.BeamWidth
	b.FaceCamera = true
	b.LightEmission = 1
	b.Transparency = NumberSequence.new(0.25)
	b.Color = ColorSequence.new(Color3.fromRGB(A.BeamColor[1], A.BeamColor[2], A.BeamColor[3]))
	b.Parent = a0
	beam = b
	beamAttachment = a0
end

-- quem é e, se ele subiu, em que andar está
local function whereText(one: Robbery, name: string): string
	local ore = if one.Floor then require(Shared:WaitForChild("LevelBook")).Ores[one.Floor] else nil
	return if ore then Locale.T("ROBBING_FLOOR", { name = name, ore = Locale.T("ORE_" .. ore.Id) }) else Locale.T("ROBBING_WHO", { name = name })
end

-- os escritos e a foto do roubo, por cima da faixa; nil = a faixa volta ao texto de sempre
local function paint(one: Robbery?, name: string)
	local frame, label = banner, bannerLabel
	if not (frame and label) then
		return
	end
	if robPane then
		robPane:Destroy()
		robPane = nil
	end
	label.Visible = one == nil
	local size = if one then H.Banner else { A.BannerW, A.BannerH }
	frame.Size = UDim2.fromOffset(size[1], size[2])
	tall = size[2]
	if not one then
		return
	end
	local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
	local side = H.Face -- a foto passa um pouco da faixa, como uma figurinha
	local pane = UI.create("Frame", { Name = "Robbery", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, BorderSizePixel = 0, Parent = frame })
	PanelKit.Face(pane, one.Id, UDim2.new(0, -12, 0.5, -side / 2), side, 3, side / 2)
	UI.label({ Name = "Title", Position = UDim2.fromOffset(side - 2, 6), Size = UDim2.new(1, -side - 12, 0, 36), Font = UI.TitleFont, Text = Locale.T("ROBBING"), ZIndex = 2, Parent = pane })
	UI.label({ Name = "Who", Position = UDim2.fromOffset(side - 2, 41), Size = UDim2.new(1, -side - 12, 0, 23), Text = whereText(one, name), ZIndex = 2, Parent = pane })
	robPane = pane
end

local function hide()
	token += 1
	active = false
	if robbery then
		siren().Hush(robbery.Index)
		edge().Hold(false)
	end
	plotIndexNow, robbery, waiting = nil, nil, nil
	paint(nil, "")
	if pulseTween then
		pulseTween:Cancel()
		pulseTween = nil
	end
	if banner then
		banner.Visible = false
		banner.BackgroundColor3 = C.Red -- o pulso parado no meio não fica para o próximo alarme
	end
	clearBeam()
	if onVisible then
		onVisible(false, 0)
	end
end

-- a beirada vermelha enquanto o ladrão está lá, no máximo Edge s
local function pulseEdge(one: Robbery)
	edge().Hold(true)
	task.spawn(function()
		while robbery == one and os.clock() - one.At < H.Edge and robberIn(one) do
			task.wait(0.2)
		end
		if robbery == one or robbery == nil then
			edge().Hold(false)
		end
	end)
end

local function show(invaderName: string?, plotIndex: number?, rob: Robbery?)
	local frame, label = banner, bannerLabel
	if not (frame and label) then
		return
	end
	token += 1
	local mine = token
	local function expire()
		task.delay(A.Timeout, function()
			if token == mine then
				hide()
			end
		end)
	end
	local name = if type(invaderName) == "string" and invaderName ~= "" then invaderName else "?"
	if string.match(name, "^RIVAL_%a+$") then
		name = Locale.T(name) -- um ladrão rival (Game/Rivals): o nome dele, no idioma daqui
	end
	label.Text = Locale.T("INVADING", { name = name })
	local now = robbery
	if rob and now and active and not rob.Horn and now.Id == rob.Id and now.Floor ~= rob.Floor then -- o mesmo ladrão trocou de andar: só o escrito muda, sem tocar de novo
		now.Floor = rob.Floor
		paint(now, name)
		expire()
		return
	end
	local before = tall
	if rob then
		robbery = rob
		paint(rob, name)
	elseif robbery and not robberIn(robbery) then -- o portão ou a porta, depois de o ladrão sair: a faixa de sempre. Com ele lá dentro, a do roubo fica
		robbery = nil
		paint(nil, name)
	end
	plotIndexNow = plotIndex
	local wasActive = active
	active = true
	frame.Visible = true
	if not wasActive then
		UI.popIn(frame)
		pulseTween = TweenService:Create(frame, TweenInfo.new(A.Pulse, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { BackgroundColor3 = C.Red:Lerp(C.White, 0.3) })
		pulseTween:Play()
	end
	if onVisible and (not wasActive or tall ~= before) then
		onVisible(true, tall + A.Gap)
	end
	buildBeam()
	if rob then
		siren().Ring(rob.Index, rob.Horn)
		pulseEdge(rob)
	end
	if os.clock() - lastPunch >= A.Repunch then
		lastPunch = os.clock()
		Juice.Punch(A.FovPunch, A.FovTime)
		Juice.Shake(A.Shake, A.ShakeTime)
		if not rob then -- no roubo quem toca é a buzina
			FX.Sound("Alarm")
		end
	end
	expire()
end

-- o roubo chegou no meio de uma cena: espera ela acabar; o ladrão saiu antes, não toca atrasado
local function wait(one: Robbery)
	local watching = waiting ~= nil
	waiting = one
	if watching then
		return
	end
	task.spawn(function()
		while waiting do
			task.wait(H.Recheck)
			local now = waiting
			if now and not robberIn(now) then
				waiting = nil
			elseif now and not inScene() then
				waiting = nil
				now.At = os.clock()
				show(now.Name, now.Index, now)
			end
		end
	end)
end

function Alarm.IsActive(): boolean
	return active
end

function Alarm.Waiting(): boolean
	return waiting ~= nil
end

function Alarm.SetTop(px: number)
	topNow = px
	if banner then
		banner.Position = UDim2.new(0.5, 0, 0, px)
	end
end

function Alarm.Start(gui: ScreenGui, visibleCallback: ((boolean, number) -> ())?)
	onVisible = visibleCallback
	local frame = UI.create("Frame", {
		Name = "AlarmBanner",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, topNow),
		Size = UDim2.fromOffset(A.BannerW, A.BannerH),
		BackgroundColor3 = C.Red,
		Visible = false,
		Parent = gui,
	}, { UI.corner(12), UI.border(C.Dark, 3) })
	UI.autoScale(frame)
	bannerLabel = UI.label({
		Size = UDim2.new(1, -24, 1, -12),
		Position = UDim2.fromOffset(12, 6),
		Text = "",
		Parent = frame,
	})
	banner = frame

	local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Alarm") :: RemoteEvent
	remote.OnClientEvent:Connect(function(isActive: any, invaderName: any, plotIndex: any, info: any)
		local ok, err = pcall(function()
			local name = if type(invaderName) == "string" then invaderName else nil
			if isActive == true and type(info) == "table" and type(info.Id) == "number" and type(plotIndex) == "number" then
				local one: Robbery = { Name = name, Index = plotIndex, Id = info.Id, Horn = info.Horn == true, At = os.clock(), Floor = tonumber(info.Floor) }
				if inScene() then
					wait(one)
				else
					show(name, plotIndex, one)
				end
			elseif isActive == true then
				show(name, if type(plotIndex) == "number" then plotIndex else nil)
			else
				hide()
			end
		end)
		if not ok then
			warn("[Alarm]", err)
		end
	end)
	player:GetAttributeChangedSignal("HomeIn"):Connect(function()
		if active then
			buildBeam() -- entrou em casa: a seta some; saiu: ela volta
		end
	end)
	local sirenOk, sirenErr = pcall(function()
		siren().Start()
	end)
	if not sirenOk then
		warn("[Alarm] HomeSiren falhou:", sirenErr)
	end
	-- nasceu de novo no meio do alarme: a seta volta no corpo novo
	player.CharacterAdded:Connect(function()
		if active then
			task.wait(A.RespawnWait)
			if active then
				buildBeam()
			end
		end
	end)
end

return Alarm
