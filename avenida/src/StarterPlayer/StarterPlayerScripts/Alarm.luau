--[[
	Alarm (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Alarme da invasão, só para o dono (Remotes.Alarm: active, invaderName?, plotIndex?): faixa vermelha pulsando no topo
	("<nome> está invadindo sua casa!"), uma seta no mundo (Beam) do jogador até a porta da base, "soco" de FOV e
	tremida pequena. Nunca muda o tipo da câmera nem tira o controle. (false) esconde tudo; some sozinho depois de
	Config.AlarmBanner.Timeout s se o servidor não mandar o fim.
	  • Alarm.Start(screenGui, onVisible)  - onVisible(visible, height) avisa o ClientMain para descer os avisos
	  • Alarm.IsActive()                   - true enquanto há alarme (as cutscenes não rodam nessa hora)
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
local fovBase: number? = nil -- FOV de antes do soco (só existe durante o soco)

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
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local plots = workspace:FindFirstChild("Plots")
	local plot = plots and index and plots:FindFirstChild("Plot" .. index)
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

-- soco de FOV: sobe e volta ao valor de antes (se vier outro soco no meio, mantém o valor original)
local function punchFov()
	local camera = workspace.CurrentCamera
	if not camera then
		return
	end
	if fovBase == nil then
		fovBase = camera.FieldOfView
	end
	local base = fovBase :: number
	local up = TweenService:Create(camera, TweenInfo.new(A.FovTime, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { FieldOfView = base + A.FovPunch })
	up.Completed:Connect(function()
		local cam = workspace.CurrentCamera
		if not cam then
			fovBase = nil
			return
		end
		local down = TweenService:Create(cam, TweenInfo.new(A.FovTime, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { FieldOfView = base })
		down.Completed:Connect(function()
			cam.FieldOfView = base
			fovBase = nil
		end)
		down:Play()
	end)
	up:Play()
end

local function hide()
	token += 1
	active = false
	plotIndexNow = nil
	if pulseTween then
		pulseTween:Cancel()
		pulseTween = nil
	end
	if banner then
		banner.Visible = false
		banner.BackgroundTransparency = 0 -- o pulso parado no meio não fica para o próximo alarme
	end
	clearBeam()
	if onVisible then
		onVisible(false, 0)
	end
end

local function show(invaderName: string?, plotIndex: number?)
	local frame, label = banner, bannerLabel
	if not (frame and label) then
		return
	end
	token += 1
	local mine = token
	local name = if type(invaderName) == "string" and invaderName ~= "" then invaderName else "?"
	label.Text = Locale.T("INVADING", { name = name })
	plotIndexNow = plotIndex
	local wasActive = active
	active = true
	frame.Visible = true
	if not wasActive then
		UI.popIn(frame)
		pulseTween = TweenService:Create(frame, TweenInfo.new(A.Pulse, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { BackgroundTransparency = 0.35 })
		pulseTween:Play()
		if onVisible then
			onVisible(true, A.BannerH + A.Gap)
		end
	end
	buildBeam()
	if os.clock() - lastPunch >= A.Repunch then
		lastPunch = os.clock()
		punchFov()
		Juice.Shake(A.Shake, A.ShakeTime)
		FX.Sound("Alarm")
	end
	task.delay(A.Timeout, function()
		if token == mine then
			hide()
		end
	end)
end

function Alarm.IsActive(): boolean
	return active
end

function Alarm.Start(gui: ScreenGui, visibleCallback: ((boolean, number) -> ())?)
	onVisible = visibleCallback
	local frame = UI.create("Frame", {
		Name = "AlarmBanner",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 0, UI.TOP_INSET + Config.UI.Toast.Margin),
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
	remote.OnClientEvent:Connect(function(isActive: any, invaderName: any, plotIndex: any)
		local ok, err = pcall(function()
			if isActive == true then
				show(if type(invaderName) == "string" then invaderName else nil, if type(plotIndex) == "number" then plotIndex else nil)
			else
				hide()
			end
		end)
		if not ok then
			warn("[Alarm]", err)
		end
	end)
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
