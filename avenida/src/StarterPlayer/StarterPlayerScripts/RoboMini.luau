--[[
	RoboMini (ModuleScript em StarterPlayer > StarterPlayerScripts): o canto do MINI DELEGADO no salão da casa (Config.Robo.Look.Home), à direita de quem
	entra. Cada sábado vencido traz uma peça (o atributo RoboParts do terreno, do Game/Robo, que quem visita também vê):
	  • de uma a quatro: um espantalho de delegado (balde, lata de tinta e cabo de vassoura) com as peças que a pessoa já tem, a sombra das que faltam e
	    a plaquinha "FALTAM 2 PEÇAS". Ele balança quando alguém chega;
	  • com as cinco: o MINI DELEGADO de verdade, de guarda: segue a pessoa com a cabeça e bate continência quando ela entra.
	Sem peça nenhuma não aparece nada. É só desenho, na tela de quem está no salão. Menos movimento: parado; gráficos leves: metade dos quadros.
	  RoboMini.Start()
	  RoboMini.Now() -> Guard?      o que está no salão agora
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local RoboBody = require(Shared:WaitForChild("RoboBody"))
local RoboPose = require(Shared:WaitForChild("RoboPose"))
local RoboRules = require(Shared:WaitForChild("RoboRules"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))
local RoboFight = require(script.Parent:WaitForChild("RoboFight"))
local RoboModel = require(script.Parent:WaitForChild("RoboModel"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RoboMini = {}

local L = Config.Robo.Look
local H = L.Home
local ALL = #Config.Robo.Parts
local K = H.High / H.Drawn
local TOP = 0.24 * K -- a altura da base
local SWAY = 1.5 -- s: quanto o espantalho balança quando alguém chega
local NEVER = -1000
local player = Players.LocalPlayer

type Held = { Set: RoboModel.Set, Rest: CFrame } -- o que balança junto
export type Guard = {
	Index: number, Plot: Instance, Folder: Folder, Frame: CFrame, Count: number, -- Frame = o chão, embaixo do meio da base, com a frente para -Z
	Body: RoboModel.Body?, Held: { Held }, Sign: TextLabel, came: number, near: boolean, wait: number, still: boolean, links: { RBXScriptConnection },
}

local guard: Guard? = nil
local started = false

local function count(plot: Instance): number
	local have = plot:GetAttribute("RoboParts")
	return if type(have) == "number" then math.clamp(math.floor(have), 0, ALL) else 0
end

-- a plaquinha encostada na base, olhando um pouco para cima
local function sign(folder: Instance, frame: CFrame, text: string): TextLabel
	local S = H.Sign
	local part = Instance.new("Part")
	part.Name, part.Size, part.Color, part.Material = "Placa", Vector3.new(S[4], S[5], 0.1) * K, Color3.fromRGB(255, 198, 58), Enum.Material.SmoothPlastic
	part.CFrame = frame * CFrame.new(Vector3.new(S[1], S[2], S[3]) * K) * CFrame.Angles(math.rad(32), 0, 0)
	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.CastShadow = true, false, false, false, false
	part.Parent = folder
	local gui = UI.create("SurfaceGui", { Face = Enum.NormalId.Front, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = 90, LightInfluence = 0.4, MaxDistance = 60, Parent = part })
	return UI.create("TextLabel", {
		Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.9, 0.74), BackgroundTransparency = 1, Font = UI.TitleFont, Text = text,
		TextColor3 = Color3.fromRGB(26, 46, 104), TextScaled = true, Skin = false, Parent = gui,
	}) :: TextLabel
end

local function build(index: number): Guard?
	local hall = HomeInside.Frame(index)
	local plots = Workspace:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. index)
	local have = if plot then count(plot) else 0
	if not (hall and plot) or have == 0 then
		return nil
	end
	local folder = Instance.new("Folder")
	folder.Name = "AvenidaRoboMini"
	local frame = hall * CFrame.new(H.X, 0, H.Z) * CFrame.Angles(0, math.rad(H.Turn), 0)
	local left = ALL - have
	local fresh: Guard = {
		Index = index, Plot = plot, Folder = folder, Frame = frame, Count = have, Body = nil, Held = {}, came = NEVER, near = false, wait = 0, still = false, links = {},
		Sign = sign(folder, frame, if left == 0 then Locale.T("ROBO_MINI") elseif left == 1 then Locale.T("ROBO_LEFT_ONE") else Locale.T("ROBO_LEFT", { count = left })),
	}
	RoboModel.Move(RoboModel.Rows(folder, RoboBody.Plinth, K), frame)
	if left == 0 then
		fresh.Body = RoboModel.Build(folder, H.High / Config.Robo.Height, true)
	else
		table.insert(fresh.Held, { Set = RoboModel.Rows(folder, RoboBody.Stand, K), Rest = CFrame.identity })
		for i, spot in RoboBody.Perch do
			local set = RoboModel.Piece(folder, i, spot[7] * K)
			if i > have then
				RoboModel.Shade(set)
			end
			table.insert(fresh.Held, { Set = set, Rest = CFrame.new(Vector3.new(spot[1], spot[2], spot[3]) * K) * CFrame.Angles(math.rad(spot[4]), math.rad(spot[5]), math.rad(spot[6])) })
		end
	end
	return fresh
end

local function step(target: Guard, dt: number)
	target.wait -= dt
	if target.wait > 0 then
		return
	end
	target.wait = if SceneKit.Low() then 1 / 15 else 1 / 30
	local now = Workspace:GetServerTimeNow()
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local gap = if root and root:IsA("BasePart") then root.Position - target.Frame.Position else nil
	local near = gap ~= nil and gap.Magnitude < H.Near + (if target.near then 3 else 0)
	local calm = UI.lessMotion()
	if near and not target.near and now - target.came > H.Again and not calm then
		target.came, target.still = now, false
		if target.Body then
			RoboFight.Say("Salute", target.Frame.Position, 0.5)
		end
	end
	target.near = near
	local since = now - target.came
	local body = target.Body
	if body then
		local look = 0
		if gap and near and not calm then
			local side = target.Frame:VectorToObjectSpace(gap)
			look = math.deg(RoboRules.Turn(0, math.atan2(-side.X, -side.Z)))
		end
		local pose, extra = RoboPose.Mini(if calm then -1 else since, if calm then 0 else now, look, H.Salute, if body.Own then L.MiniPoses else nil)
		RoboModel.Place(body, target.Frame * CFrame.new(0, TOP, 0), pose, extra, now)
	elseif since < SWAY or not target.still then
		target.still = since >= SWAY
		local much = if target.still then 0 else math.rad(7) * math.exp(-since * 2.6) * math.sin(since * 12)
		local at = target.Frame * CFrame.new(0, TOP, 0) * CFrame.Angles(much * 0.4, 0, much) * CFrame.new(0, -TOP, 0)
		for _, held in target.Held do
			RoboModel.Move(held.Set, at * held.Rest)
		end
	end
end

local function close()
	local old = guard
	guard = nil
	if old then
		for _, link in old.links do
			link:Disconnect()
		end
		old.Folder:Destroy()
	end
end

local function open(index: number)
	close()
	local plots = Workspace:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. index)
	if not plot then
		return
	end
	local target = build(index)
	local changed = plot:GetAttributeChangedSignal("RoboParts"):Connect(function() -- a peça de hoje chegou com o salão na tela
		if HomeInside.Shown(index) then
			open(index)
		end
	end)
	if not target then
		target = { Index = index, Plot = plot, Folder = Instance.new("Folder"), Frame = CFrame.identity, Count = 0, Held = {}, links = { changed } } :: any
		guard = target
		return
	end
	guard = target
	table.insert(target.links, changed)
	step(target, 1)
	target.Folder.Parent = Workspace
	local warned = false
	table.insert(target.links, RunService.PreRender:Connect(function(dt)
		local ok, err = pcall(step, target, dt)
		if not ok and not warned then
			warned = true
			warn("[RoboMini]", err)
		end
	end))
end

function RoboMini.Now(): Guard?
	return guard
end

function RoboMini.Start()
	if started or not (Config.Home.On and Config.Robo.Enabled) then
		return
	end
	started = true
	local function show(index: number, on: boolean)
		local ok, err = pcall(function()
			if on then
				open(index)
			elseif guard and guard.Index == index then
				close()
			end
		end)
		if not ok then
			warn("[RoboMini]", err)
		end
	end
	HomeInside.Changed:Connect(show)
	local at = HomeInside.Now()
	if at then
		show(at, true)
	end
end

return RoboMini
