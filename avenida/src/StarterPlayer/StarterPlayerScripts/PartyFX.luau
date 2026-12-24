--[[
	PartyFX (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A Festa na Avenida (a loja de Robux) na tela de cada um: o cartaz com o nome de quem deu a festa, papel picado e foguetes no céu, em
	volta de quem olha, por Seconds s. Só enfeite: nada colide, nada tapa o caminho e nada muda no jogo. Com gráficos baixos ou "menos
	movimento", um foguete de vez em quando e sem papel picado. O estouro é o efeito "Firework" do FX (um modelo VFX/Firework, feito no VFX
	Studio, toca no lugar).
	  PartyFX.Start(playerGui, { Name, Seconds })  - começa a festa (o Event "Party" do servidor); outra no meio recomeça
	  PartyFX.Pose({ Model, UserId })              - a pose do VIP (o Event "VipPose"), com o brilho dourado
]]

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local PartyFX = {}

local P = Config.Store.Party
local C = UI.Colors
local FAR = Config.FX.Escape.Far -- longe disso (studs) a pose dos outros não é desenhada
local serial = 0
local gui: ScreenGui? = nil

local function between(range: { number }): number
	return range[1] + math.random() * (range[2] - range[1])
end

-- o cartaz: o letreiro do jogo e, embaixo, quem pagou a festa. Fica no alto e some sozinho
local function banner(parent: Instance, name: string)
	local title, fade = UI.burst(parent, "PartyTitle", Locale.T("PARTY_TITLE"), 74, 0.27)
	local by = UI.create("Frame", {
		Name = "PartyBy", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0.27, 0), Size = UDim2.fromOffset(480, 50), BackgroundColor3 = C.Action, Skin = {}, Parent = parent,
	}, { UI.corner(16), UI.border(C.Ink, 4) })
	UI.label({
		Name = "Text", Position = UDim2.fromOffset(16, 6), Size = UDim2.new(1, -32, 1, -12), Text = Locale.T("PARTY_BY", { name = name }), TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 2, Parent = by,
	})
	UI.autoScale(by)
	-- logo abaixo da palavra, na escala da tela
	local function under()
		by.Position = UDim2.new(0.5, 0, 0.27, math.floor(52 * UI.currentScale()))
	end
	under()
	UI.popIn(by)
	task.delay(P.Banner, function()
		if not title.Parent then
			return -- outra festa começou e tirou este cartaz
		end
		fade(0.4)
		UI.popOut(by, 0.3)
		task.delay(0.5, function()
			title:Destroy()
			by:Destroy()
		end)
	end)
end

-- o estouro, longe e baixo (art/sons/festa.py); sem o ID, mudo
local function pop()
	local id = AssetIds.som_festa_fogos
	if not id then
		return
	end
	local sound = Instance.new("Sound")
	sound.Name, sound.SoundId, sound.Volume = "PartyPop", id, P.Volume
	sound.PlaybackSpeed = 0.88 + math.random() * 0.24 -- nenhum foguete soa igual ao de antes
	sound.Parent = SoundService
	sound:Play()
	Debris:AddItem(sound, 4)
end

-- um foguete: sobe perto de quem olha, mais para a frente do que para trás, e estoura
local function rocket()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local from = camera.CFrame
	local look = Vector3.new(from.LookVector.X, 0, from.LookVector.Z)
	local ahead = if look.Magnitude > 0.05 then math.atan2(-look.X, -look.Z) else 0
	local turn = ahead + (math.random() - 0.5) * math.rad(150)
	local far = between(P.Near)
	local ground = Vector3.new(from.X, 0, from.Z) + Vector3.new(-math.sin(turn), 0, -math.cos(turn)) * far
	local i = math.random(#P.Colors)
	local j = (i + math.random(#P.Colors - 1) - 1) % #P.Colors + 1 -- o miolo nunca é da cor de fora
	FX.Play("Firework", ground + Vector3.new(0, between(P.Height), 0), { outer = P.Colors[i], inner = P.Colors[j] })
	task.delay(P.Rise, pop)
end

function PartyFX.Start(playerGui: Instance, data: any)
	if type(data) ~= "table" or type(data.Name) ~= "string" then
		return
	end
	local seconds = if type(data.Seconds) == "number" and data.Seconds == data.Seconds then math.clamp(data.Seconds, 1, 120) else Config.Store.Items.Party.Fireworks
	serial += 1
	local mine = serial
	if gui then
		gui:Destroy()
	end
	local screen: ScreenGui = UI.create("ScreenGui", {
		Name = "AvenidaParty", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = Config.HeistTitle.DisplayOrder - 1, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = playerGui,
	})
	gui = screen
	local calm = UI.lessMotion() or Players.LocalPlayer:GetAttribute("LowGfx") == true
	FX.Sound("Legendary")
	banner(screen, data.Name)
	if not calm then
		Juice.Confetti(screen, P.Confetti)
		task.delay(seconds / 2, function()
			if serial == mine then
				Juice.Confetti(screen, P.ConfettiAgain)
			end
		end)
	end
	task.spawn(function()
		local ends = os.clock() + seconds
		while serial == mine and os.clock() < ends do
			rocket()
			task.wait(if calm then P.Low else between(P.Every))
		end
		task.wait(3) -- o último papel termina de cair
		if serial == mine then
			gui = nil
			screen:Destroy()
		end
	end)
end

function PartyFX.Pose(data: any)
	local model = type(data) == "table" and data.Model
	if typeof(model) ~= "Instance" or not model:IsA("Model") or not model.Parent then
		return
	end
	local root = model:FindFirstChild("HumanoidRootPart")
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if not root or not root:IsA("BasePart") or not humanoid then
		return
	end
	local camera = Workspace.CurrentCamera
	if camera and (camera.CFrame.Position - root.Position).Magnitude > FAR then
		return
	end
	local stop = BodyAnim.Play(model, "VipPose")
	if not stop then
		return
	end
	FX.Play("VipPose", model)
	-- andou, pulou ou foi golpeado: a pose sai na hora
	local moved: RBXScriptConnection? = nil
	local function finish()
		if moved then
			moved:Disconnect()
			moved = nil
			stop()
		end
	end
	moved = humanoid:GetPropertyChangedSignal("MoveDirection"):Connect(function()
		if humanoid.MoveDirection.Magnitude > 0.1 then
			finish()
		end
	end)
	task.delay(4, finish)
end

return PartyFX
