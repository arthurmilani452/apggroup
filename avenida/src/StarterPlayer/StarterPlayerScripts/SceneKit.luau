--[[
	SceneKit (ModuleScript em StarterPlayer > StarterPlayerScripts): o que as cenas curtas (BaseUp, MugShot, VaultCam, Crowd, LiveBody, Cheer e
	ZoneTitle) têm em comum. Puro enfeite, só nesta tela.
	  SceneKit.Calm()                          dá para passar cena agora? (vivo, de pé, sem malote, sem ninguém atrás, sem invasão, sem outra cena e na
	                                           rua: dentro de uma casa, o atributo HomeIn, a câmera não sai voando para o quintal; e fora da corrida)
	  SceneKit.Busy()                          tem outra cena na tela, ou alarme na base da pessoa?
	  SceneKit.Low() / SceneKit.Still()        gráficos baixos / menos movimento
	  SceneKit.Body(player?)                   o boneco e a raiz dele (nil sem boneco vivo)
	  SceneKit.Notes(at, floor, count, def)    notas de dinheiro voando de um ponto (as contas são do BaseUpRules.Note)
	  SceneKit.Ring(at, size, def)             um anel de luz abrindo no chão
	  SceneKit.Flash(at, def, range)           um clarão que apaga
	  SceneKit.Statue(model, parent)           uma cópia do boneco para as cenas 3D dentro das telas (ViewportFrame): sem física nem animação, cada peça
	                                           posta à mão. statue.Place(chão, pose): em pé naquele ponto, com a pose { junta = { x, y, z, px, py, pz } } em
	                                           radianos (o BodyClips.Sample) ou nil; statue.At[nome] = onde cada peça ficou; statue.Tall = a altura dela
	  SceneKit.Rad(pose)                       uma pose escrita em graus (Config) virando a do Statue
	  SceneKit.Money(n)                        "1.200" ou "1,200", conforme a língua
]]

local Debris = game:GetService("Debris")
local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: any
local BaseUpRules = require(Shared:WaitForChild("BaseUpRules"))
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local Alarm = require(script.Parent:WaitForChild("Alarm"))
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
	return localPlayer:GetAttribute("HomeIn") == nil and localPlayer:GetAttribute("Racing") ~= true and Cutscenes.Calm()
end

function SceneKit.Busy(): boolean
	return Cutscenes.Busy() or Alarm.IsActive()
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

-- um desenhinho que sobe e some (o coração, o Z do sono); `name` = a chave no AssetIds. Sem a imagem enviada, nada: nunca um texto no lugar dela
function SceneKit.Bubble(at: Vector3, name: string, size: number, count: number)
	local image = AssetIds[name]
	if type(image) ~= "string" or image == "" then
		return
	end
	local point = Instance.new("Attachment")
	point.Name = "SceneBubble"
	point.Parent = Workspace.Terrain
	point.WorldPosition = at
	local e = Instance.new("ParticleEmitter")
	e.Texture, e.Rate, e.LightInfluence = image, 0, 0
	e.Lifetime, e.Speed = NumberRange.new(1.2, 1.6), NumberRange.new(1.7, 2.5)
	e.EmissionDirection, e.SpreadAngle = Enum.NormalId.Top, Vector2.new(26, 26)
	e.Rotation, e.RotSpeed, e.Drag = NumberRange.new(-14, 14), NumberRange.new(-12, 12), 0.7
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.18, size), NumberSequenceKeypoint.new(1, size * 1.12) })
	e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.7, 0), NumberSequenceKeypoint.new(1, 1) })
	e.Parent = point
	e:Emit(count)
	Debris:AddItem(point, 2)
end

function SceneKit.Money(n: number): string
	return Format.Number(math.max(0, math.floor(n)), 0, if Locale.Language() == "pt" then "." else ",")
end

function SceneKit.Rad(pose: { [string]: { number } }): { [string]: { number } }
	local out = {}
	for joint, v in pose do
		out[joint] = { math.rad(v[1]), math.rad(v[2]), math.rad(v[3]), v[4] or 0, v[5] or 0, v[6] or 0 }
	end
	return out
end

type Bone = { from: BasePart, to: BasePart, c0: CFrame, back: CFrame, name: string, rest: CFrame? }
export type Statue = {
	Model: Model,
	Root: BasePart,
	R6: boolean,
	Tall: number,
	At: { [string]: CFrame }, -- pelo nome da peça (Head, RightHand, "Right Arm"...)
	Size: { [string]: Vector3 },
	Place: (CFrame, { [string]: { number } }?) -> (),
}

local JUNK = { "LuaSourceContainer", "Sound", "BillboardGui", "Highlight", "Tool", "ParticleEmitter", "Trail", "Beam", "Light", "ForceField", "ProximityPrompt", "BodyMover" }

function SceneKit.Statue(source: Model, parent: Instance): Statue?
	local archivable = source.Archivable
	source.Archivable = true
	local rig = source:Clone()
	source.Archivable = archivable
	local root = rig and rig:FindFirstChild("HumanoidRootPart")
	if not (rig and root and root:IsA("BasePart")) then
		return nil
	end
	for _, d in rig:GetDescendants() do
		if d.Name == "MaloteBack" then
			d:Destroy()
			continue
		end
		for _, class in JUNK do
			if d:IsA(class) then
				d:Destroy()
				break
			end
		end
	end
	local humanoid = rig:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		humanoid.EvaluateStateMachine = false
	end
	local all: { BasePart }, bones: { Bone }, stuck: { { BasePart } } = {}, {}, {}
	for _, d in rig:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored, d.CanCollide, d.CanTouch, d.CanQuery = true, false, false, false
			table.insert(all, d)
		elseif d:IsA("Motor6D") then
			if d.Part0 and d.Part1 then
				table.insert(bones, { from = d.Part0, to = d.Part1, c0 = d.C0, back = d.C1:Inverse(), name = d.Name, rest = nil })
			end
		elseif d:IsA("AnimationConstraint") then
			local a, b = (d :: any).Attachment0, (d :: any).Attachment1
			if a and b then
				table.insert(bones, { from = a.Parent, to = b.Parent, c0 = a.CFrame, back = b.CFrame:Inverse(), name = d.Name, rest = nil })
			end
		elseif d:IsA("JointInstance") or d:IsA("WeldConstraint") then
			local a, b = (d :: any).Part0, (d :: any).Part1
			if a and b then
				table.insert(stuck, { a, b })
			end
		end
	end
	local r6 = rig:FindFirstChild("Torso") ~= nil and rig:FindFirstChild("UpperTorso") == nil
	local scale = root.Size.Y / 2
	local stand = if r6 or not (humanoid and humanoid.HipHeight > 0) then 3 * scale else humanoid.HipHeight + root.Size.Y / 2
	-- da raiz para fora: primeiro as juntas, depois o que está colado nelas (chapéu, cabelo, mochila)
	local order: { Bone }, placed: { [BasePart]: boolean } = {}, { [root] = true }
	local moved = true
	while moved do
		moved = false
		for _, bone in bones do
			if placed[bone.from] and not placed[bone.to] then
				placed[bone.to] = true
				bone.rest = if r6 then bone.c0.Rotation else nil
				table.insert(order, bone)
				moved = true
			end
		end
	end
	local glued: { { part: BasePart, to: BasePart, offset: CFrame } } = {}
	local function glue(part: BasePart, to: BasePart)
		placed[part] = true
		table.insert(glued, { part = part, to = to, offset = to.CFrame:ToObjectSpace(part.CFrame) })
	end
	moved = true
	while moved do
		moved = false
		for _, pair in stuck do
			local a, b = pair[1], pair[2]
			if placed[a] and not placed[b] then
				glue(b, a)
				moved = true
			elseif placed[b] and not placed[a] then
				glue(a, b)
				moved = true
			end
		end
	end
	for _, part in all do
		if not placed[part] then
			glue(part, root)
		end
	end
	local at: { [BasePart]: CFrame } = {}
	local statue: Statue = { Model = rig, Root = root, R6 = r6, Tall = 0, At = {}, Size = {}, Place = nil :: any }
	function statue.Place(floor: CFrame, pose: { [string]: { number } }?)
		local p = if pose and r6 then BodyClips.ToR6(pose) else pose or {}
		at[root] = floor * CFrame.new(0, stand, 0)
		for _, bone in order do
			local v = p[bone.name]
			local turn = CFrame.identity
			if v then
				turn = CFrame.Angles(v[1], v[2], v[3])
				if bone.from == root then
					turn = CFrame.new(v[4] * scale, v[5] * scale, v[6] * scale) * turn
					if r6 then -- no R6 a junta da raiz é no meio do tronco; os clipes giram pelo quadril
						turn = CFrame.new(0, -1, 0) * turn * CFrame.new(0, 1, 0)
					end
				end
				if bone.rest then
					turn = bone.rest:Inverse() * turn * bone.rest
				end
			end
			at[bone.to] = at[bone.from] * bone.c0 * turn * bone.back
		end
		for _, g in glued do
			at[g.part] = at[g.to] * g.offset
		end
		for part, cf in at do
			part.CFrame = cf
			statue.At[part.Name] = cf
			statue.Size[part.Name] = part.Size
		end
	end
	rig.Name = "Statue"
	rig.Parent = parent
	statue.Place(CFrame.identity)
	local head = rig:FindFirstChild("Head")
	statue.Tall = if head and head:IsA("BasePart") then at[head].Y + head.Size.Y / 2 else 5 * scale
	return statue
end

return SceneKit
