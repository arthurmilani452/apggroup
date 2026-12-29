--[[
	FloorLift (ModuleScript em StarterPlayer > StarterPlayerScripts): o ELEVADOR em 3D (as peças: Shared/FloorRooms.Lift; o lugar: HomeLayout.Lift no salão, a parede da frente
	nos andares). É só desenho, na tela de quem está vendo a sala: a colisão é do servidor.
	  FloorLift.Mount(base, andar, topo, pai) -> lift     andar = 1: o do salão. topo = o andar mais alto da base: uma luzinha para cada um
	    lift.Frame                    o quadro dele: a origem no meio do vão, no piso; -Z = a sala
	    lift.Swing(aberta)            a porta dupla corre para os lados (ou volta), em Leaf segundos, com o som
	    lift.Light(andar)             a luz do andar: onde a cabine está
	    lift.Look()                   some enquanto a câmera está atrás da porta dele (o Floors chama de tanto em tanto)
	    lift.Drop()
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local FloorLayout = require(Shared:WaitForChild("FloorLayout"))
local FloorRooms = require(Shared:WaitForChild("FloorRooms"))
local HomeLayout = require(Shared:WaitForChild("HomeLayout"))
local LevelBook = require(Shared:WaitForChild("LevelBook"))
local FX = require(script.Parent:WaitForChild("FX"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local FloorLift = {}

local LEAF = 0.45 -- a porta leva tanto para abrir ou fechar (s)
local HALL = { 236, 226, 206 } -- a luzinha do salão

export type Lift = { Frame: CFrame, Floor: number, Swing: (boolean) -> (), Light: (number) -> (), Look: () -> (), Drop: () -> () }

local function hex(n: number): Color3
	return Color3.fromRGB(bit32.rshift(n, 16), bit32.band(bit32.rshift(n, 8), 255), bit32.band(n, 255))
end

-- uma peça do FloorRooms no mundo desta tela (o FloorPile usa também)
function FloorLift.Piece(def: any, frame: CFrame, parent: Instance): Part
	local part = Instance.new("Part")
	part.Name = def.Name
	part.Shape = (Enum.PartType :: any)[def.Kind]
	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery = true, false, false, false
	part.TopSurface, part.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	part.Size, part.Color, part.Material, part.Transparency = Vector3.new(def.Size[1], def.Size[2], def.Size[3]), hex(def.Color), (Enum.Material :: any)[def.Material], def.Alpha
	part.CastShadow = false
	local turn = def.Turn or { 0, 0, 0 }
	part.CFrame = frame * CFrame.new(def.At[1], def.At[2], def.At[3]) * CFrame.Angles(math.rad(turn[1]), math.rad(turn[2]), math.rad(turn[3]))
	part.Parent = parent
	return part
end

local function frameOf(index: number, floor: number): CFrame?
	if floor > 1 then
		return HomeInside.FloorFrame(index, floor)
	end
	local hall, at = HomeInside.Frame(index), HomeLayout.Lift
	return if hall then hall * CFrame.new(at.X, 0, at.Z) * CFrame.Angles(0, math.rad(at.Yaw), 0) else nil
end

function FloorLift.Mount(index: number, floor: number, top: number, parent: Instance): Lift?
	local frame = frameOf(index, floor)
	if not frame then
		return nil
	end
	local model = Instance.new("Model")
	model.Name = "Elevador"
	local leaves: { { part: BasePart, at: CFrame, slide: number } } = {}
	for _, def in FloorRooms.Lift() do
		local part = FloorLift.Piece(def, frame, model)
		if def.Slide then
			table.insert(leaves, { part = part, at = part.CFrame, slide = def.Slide })
		end
	end
	local dots: { BasePart } = {}
	for i = 1, top do
		dots[i] = FloorLift.Piece({ Name = "Luz_Andar" .. i, Kind = "Ball", At = FloorRooms.Dot(i, top), Size = { 0.3, 0.3, 0.3 }, Color = 0, Material = "SmoothPlastic", Alpha = 0 }, frame, model)
	end
	local lamp = Instance.new("PointLight") -- a luz da cabine: só com a porta aberta
	lamp.Color, lamp.Range, lamp.Brightness, lamp.Shadows, lamp.Enabled = Color3.fromRGB(255, 220, 168), 9, 0.7, false, false
	lamp.Parent = model:FindFirstChild("Luz_Cabine")
	model.Parent = parent

	local open, goal, link, veiled = 0, 0, nil :: RBXScriptConnection?, false
	local function put()
		local parts, frames = {}, {}
		local k = open * open * (3 - 2 * open)
		for i, leaf in leaves do
			parts[i], frames[i] = leaf.part, leaf.at * CFrame.new(leaf.slide * k, 0, 0)
		end
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
		lamp.Enabled = open > 0.05
	end
	local lift = { Frame = frame, Floor = floor } :: any
	function lift.Swing(on: boolean)
		if goal == (if on then 1 else 0) then
			return
		end
		goal = if on then 1 else 0
		FX.Sound("ShutterUp", (frame * CFrame.new(0, 4, 0)).Position, 0.22, if on then 1.5 else 1.3)
		if UI.lessMotion() then
			open = goal
			put()
			return
		end
		link = link or RunService.PreRender:Connect(function(dt)
			open = if goal > open then math.min(goal, open + dt / LEAF) else math.max(goal, open - dt / LEAF)
			put()
			if open == goal and link then
				link:Disconnect()
				link = nil
			end
		end)
	end
	function lift.Light(at: number)
		for i, dot in dots do
			local on = i == at
			local tone = if i == 1 then HALL else LevelBook.Ores[i].Tone[if on then 2 else 1]
			local k = if on then 0.9 else 0.42
			dot.Color = Color3.fromRGB(tone[1] * k, tone[2] * k, tone[3] * k)
			dot.Material = if on then Enum.Material.Neon else Enum.Material.SmoothPlastic
			dot.Size = Vector3.one * (if on then 0.36 else 0.27)
		end
	end
	function lift.Look()
		local camera = Workspace.CurrentCamera
		if not camera then
			return
		end
		local at = frame:PointToObjectSpace(camera.CFrame.Position)
		local L = FloorLayout.Lift
		local hide = at.Z > L.D or (at.Z > -0.4 and math.abs(at.X) < L.W / 2 + 1 and at.Y < L.H + 1)
		if hide ~= veiled then
			veiled = hide
			for _, part in model:GetChildren() do
				(part :: any).LocalTransparencyModifier = if hide then 1 else 0
			end
		end
	end
	function lift.Drop()
		if link then
			link:Disconnect()
			link = nil
		end
		model:Destroy()
	end
	lift.Light(floor)
	return lift
end

return FloorLift
