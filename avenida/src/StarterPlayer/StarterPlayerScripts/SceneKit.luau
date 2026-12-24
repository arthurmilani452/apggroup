--[[
	SceneKit (ModuleScript em StarterPlayer > StarterPlayerScripts): o que as cenas curtas (BaseUp, MugShot, VaultCam, Crowd, LiveBody, Cheer e
	ZoneTitle) têm em comum. Puro enfeite, só nesta tela.
	  SceneKit.Calm()                          dá para passar cena agora? (vivo, de pé, sem malote, sem ninguém atrás, sem invasão e sem outra cena)
	  SceneKit.Low() / SceneKit.Still()        gráficos baixos / menos movimento
	  SceneKit.Body(player?)                   o boneco e a raiz dele (nil sem boneco vivo)
	  SceneKit.Notes(at, floor, count, def)    notas de dinheiro voando de um ponto (as contas são do BaseUpRules.Note)
	  SceneKit.Ring(at, size, def)             um anel de luz abrindo no chão
	  SceneKit.Flash(at, def, range)           um clarão que apaga
]]

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BaseUpRules = require(Shared:WaitForChild("BaseUpRules"))
local Config = require(Shared:WaitForChild("Config"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local SceneKit = {}

local localPlayer = Players.LocalPlayer
local random = Random.new()
local AWAY = CFrame.new(0, -500, 0)

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end
SceneKit.Color = rgb

function SceneKit.Calm(): boolean
	return Cutscenes.Calm()
end

function SceneKit.Low(): boolean
	return localPlayer:GetAttribute("LowGfx") == true
end

function SceneKit.Still(): boolean
	return UI.lessMotion()
end

function SceneKit.Body(player: Player?): (Model?, BasePart?, Humanoid?)
	local character = (player or localPlayer).Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character and root and root:IsA("BasePart") and humanoid and humanoid.Health > 0 then
		return character, root, humanoid
	end
	return nil, nil, nil
end

-- floor = a altura do chão no mundo; def = Config.BaseUp.Note (ou outro igual)
function SceneKit.Notes(at: Vector3, floor: number, count: number, def: any)
	local parts: { BasePart }, frames: { CFrame }, lucks: { { number } } = {}, {}, {}
	local size = Vector3.new(def.Size[1], def.Size[2], def.Size[3])
	for i = 1, math.ceil(count * (if SceneKit.Low() then Config.BaseUp.LowNotes else 1)) do
		local bill = FX.Block(FX.Folder(), size, def.Color)
		local face = FX.Block(FX.Folder(), Vector3.new(size.X * 0.42, size.Y * 1.35, size.Z * 0.56), def.Face) -- o miolo claro
		bill.Name, face.Name = "SceneNote", "SceneNote"
		bill.CFrame, face.CFrame = AWAY, AWAY
		table.insert(parts, bill)
		table.insert(parts, face)
		lucks[i] = { random:NextNumber(), random:NextNumber(), random:NextNumber(), random:NextNumber(), random:NextNumber(), random:NextNumber() }
	end
	if #parts == 0 then
		return
	end
	local t0 = os.clock()
	local link: RBXScriptConnection
	link = RunService.PreRender:Connect(function()
		local t = os.clock() - t0
		if t > def.Life + 0.2 then
			link:Disconnect()
			for _, part in parts do
				part:Destroy()
			end
			return
		end
		for i, luck in lucks do
			local x, y, z, yaw, tilt, left = BaseUpRules.Note(def, luck, t, floor + 0.08 + i * 0.004 - at.Y)
			local cf = if left > 0 then CFrame.new(at.X + x, at.Y + y, at.Z + z) * CFrame.Angles(tilt, yaw, tilt * 0.6) else AWAY
			frames[i * 2 - 1], frames[i * 2] = cf, cf
			if left < 1 then
				parts[i * 2 - 1].Transparency, parts[i * 2].Transparency = 1 - left, 1 - left
			end
		end
		workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end)
end

function SceneKit.Ring(at: Vector3, size: number, def: any)
	if SceneKit.Still() then
		return
	end
	local ring = FX.Block(FX.Folder(), Vector3.new(0.3, size * 0.5, size * 0.5), def.Color, Enum.PartType.Cylinder)
	ring.Name = "SceneRing"
	ring.Material = Enum.Material.Neon
	ring.Transparency = 0.35
	ring.CFrame = CFrame.new(at) * CFrame.Angles(0, 0, math.pi / 2)
	TweenService:Create(ring, TweenInfo.new(def.Time, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Size = Vector3.new(0.1, size * def.Grow, size * def.Grow), Transparency = 1 }):Play()
	Debris:AddItem(ring, def.Time + 0.1)
end

function SceneKit.Flash(at: Vector3, def: any, range: number)
	if SceneKit.Low() then
		return
	end
	local spot = FX.Block(FX.Folder(), Vector3.one * 0.2, def.Color)
	spot.Name = "SceneFlash"
	spot.Transparency = 1
	spot.CFrame = CFrame.new(at)
	local light = Instance.new("PointLight")
	light.Color = rgb(def.Color)
	light.Range = math.min(60, range)
	light.Brightness = def.Brightness
	light.Parent = spot
	TweenService:Create(light, TweenInfo.new(def.Time, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Brightness = 0 }):Play()
	Debris:AddItem(spot, def.Time + 0.1)
end

return SceneKit
