--[[
	Exporta em JSON, para o Blender (Bases.py) e para o pytest (tests/test_bases.py), as peças em blocos que o PlotBuilder de
	verdade (no Lune, pelo shim da prévia) monta para as coisas das bases que o Task 27 troca por modelos: os muros dos oito
	minérios (com o portão), a máquina de dinheiro, a placa do dono e a esteira, cada uma no frame do modelo dela, mais as medidas do
	Config.PlotLook e as âncoras do terreno (do lugar gerado: rode o build.py antes).

	  lune run avenida/art/blender/baselayout.luau <raiz do repositório> <saída.json>

	JSON: plot (width, depth), anchors (nome -> { x, y, z } no frame do terreno), look (Wall, Sink, FloorTop, GateWidth,
	FenceHeight, Fence, Machine, FarmMachines, FarmSpacing, Treadmill, Colors, Lamp, WallModelAlpha), fences =
	[{ level, blocks (Built.Fence), gate (Built.Gate e as filhas) }] no frame do terreno, machine/treadmill = { frame
	(o ponto do frame no terreno), blocks } e treadmill.signPoint; trainingSign = o Config.FX.Treadmill.Sign; gamesBoard = o quadro
	dos jogos do lado da esteira (Shared/TreadmillMenu): W, H, Ears, Tilt e places, o de quem passa e o do dono em cada tela. Cada peça: { name, class, shape, pos, rot (9, por linhas),
	size, color, material, alpha, solid, parent }. As cores saem sem a variação de brilho por peça (Jitter = 0).
]]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local args = process.args
if #args < 2 then
	print("uso: lune run baselayout.luau <raiz do repositório> <saída.json>")
	process.exit(1)
end
local ROOT = args[1]
local SHARED = ROOT .. "/avenida/src/ReplicatedStorage/Shared"

local sources: { [string]: string } = {
	PlotBuilder = fs.readFile(ROOT .. "/avenida/src/ServerScriptService/Game/PlotBuilder.luau"),
}
for _, entry in fs.readDir(SHARED) do
	if string.sub(entry, -5) == ".luau" then
		sources[string.sub(entry, 1, -6)] = fs.readFile(SHARED .. "/" .. entry)
	end
end
local Shim = luau.load(fs.readFile(ROOT .. "/avenida/tools/preview/plotshim.luau"), { debugName = "plotshim" })()
local builder, load = Shim.Load(sources)
local Config = load("Config")
local Look = Config.PlotLook
-- as cores exatas do Config, sem a variação de brilho por peça: o modelo junta as peças da mesma cor numa MeshPart só
Look.Jitter = 0

local function round(v: number): number
	return math.floor(v * 1000 + 0.5) / 1000
end

-- o terreno 1 do lugar gerado (todo terreno tem as mesmas âncoras no frame dele)
local game = roblox.deserializePlace(fs.readFile(ROOT .. "/avenida/place/AvenidaDoAssalto.rbxlx"))
local plot = nil
for _, p in game:GetService("Workspace"):FindFirstChild("Plots"):GetChildren() do
	if p:GetAttribute("Index") == 1 then
		plot = p
	end
end
assert(plot, "o lugar não tem o terreno 1")
local base = plot:FindFirstChild("Anchors").CFrame
local anchors, frames = {}, {}
for _, att in plot:FindFirstChild("Anchors"):GetChildren() do
	if att:IsA("Attachment") then
		local p = att.CFrame.Position
		anchors[att.Name] = { round(p.X), round(p.Y), round(p.Z) }
		frames[att.Name] = att.CFrame
	end
end

-- uma peça no frame `frame` (no espaço do terreno)
local function row(part: any, frame: any): any
	local rel = frame:ToObjectSpace(base:ToObjectSpace(part.CFrame))
	local c = { rel:GetComponents() }
	local rot = {}
	for i = 4, 12 do
		table.insert(rot, round(c[i]))
	end
	local s = part.Size
	local shape = "Block"
	if part.ClassName == "Part" then
		shape = part.Shape.Name
	end
	return {
		name = part.Name,
		class = part.ClassName,
		shape = shape,
		pos = { round(c[1]), round(c[2]), round(c[3]) },
		rot = rot,
		size = { round(s.X), round(s.Y), round(s.Z) },
		color = { math.floor(part.Color.R * 255 + 0.5), math.floor(part.Color.G * 255 + 0.5), math.floor(part.Color.B * 255 + 0.5) },
		material = part.Material.Name,
		alpha = round(part.Transparency),
		solid = part.CanCollide,
		parent = part.Parent and part.Parent.Name or "",
	}
end

local function rows(root: any, frame: any): { any }
	local list = {}
	if root then
		for _, part in Shim.Parts(root) do
			table.insert(list, row(part, frame))
		end
	end
	return list
end

local fences = {}
local heights = {}
for level, ore in load("LevelBook").Ores do -- o muro de cada minério, no nível em que ele chega
	heights[level] = Config.Fence[level].Height
	local built = Shim.Build(builder, plot, 1, { House = 1, Fence = level, Farm = ore.From, Pistons = {} })
	table.insert(fences, {
		level = level,
		blocks = rows(built:FindFirstChild("Fence"), roblox.CFrame.identity),
		gate = rows(built:FindFirstChild("Gate"), roblox.CFrame.identity),
	})
	built:Destroy()
end

local built = Shim.Build(builder, plot, 1, { House = 1, Fence = 0, Farm = 1, Pistons = {} })
local farm = anchors.Farm
local machineAt = { farm[1], 0, farm[3] }
-- a esteira fica girada, em cima do palco: as peças dela saem no frame da âncora inteiro (o lugar, a altura e o giro)
local T = Look.Treadmill
local treadFrame = frames.Treadmill or roblox.CFrame.new(T.At[1], T.Up, T.At[2]) * roblox.CFrame.Angles(0, math.rad(T.Yaw), 0)
local treadAt = { round(treadFrame.Position.X), round(treadFrame.Position.Y), round(treadFrame.Position.Z) }
local function frameOf(at: { number }): any
	return roblox.CFrame.new(at[1], at[2], at[3])
end
local console = built:FindFirstChild("Treadmill"):FindFirstChild("Console")
local point = treadFrame:ToObjectSpace(base:ToObjectSpace(console.CFrame * console:FindFirstChild("SignPoint").CFrame)).Position

-- o quadro dos jogos: o lugar de quem passa e o do dono em cada tela deitada (com o celular em pé ele fica no de quem passa, ou por cima da lona)
local Menu, M, S = load("TreadmillMenu"), Config.FX.TreadmillMenu, Config.UI.Scale
local gamesBoard = { W = M.W, H = M.H, Ears = M.Ears, Tilt = M.Tilt, places = { stand = Menu.Stand() } }
for _, size in { { 812, 375, true }, { 640, 360, true }, { 1024, 768, true }, { 1280, 720, false }, { 1920, 1080, false } } do
	local w, h = size[1], size[2]
	gamesBoard.places[`{w}x{h}`] = Menu.Beside({
		W = w, H = h, Touch = size[3], Scale = math.clamp(math.min(w / S.RefW, h / S.RefH), S.Min, S.Max), Inset = 58,
		Dock = Config.FX.Treadmill.Bar.H, DockW = Config.FX.Treadmill.Bar.W,
	})
end

local out = {
	plot = { width = Config.Map.PlotWidth, depth = Config.Map.PlotDepth },
	anchors = anchors,
	look = {
		Wall = Look.Wall,
		Sink = Look.Sink,
		FloorTop = Look.FloorTop,
		GateWidth = Look.GateWidth,
		GateLeaf = Look.GateLeaf,
		FenceHeight = heights,
		Fence = Look.Fence,
		Machine = Look.Machine,
		FarmMachines = Look.FarmMachines,
		FarmSpacing = Look.FarmSpacing,
		Treadmill = Look.Treadmill,
		Colors = Look.Colors,
		Lamp = Look.Lamp,
		Padlock = Look.Padlock,
		WallModelAlpha = Config.Combat.WallModelAlpha,
	},
	fences = fences,
	machine = { frame = machineAt, blocks = rows(built:FindFirstChild("FarmMachine1"), frameOf(machineAt)) },
	treadmill = {
		frame = treadAt,
		blocks = rows(built:FindFirstChild("Treadmill"), treadFrame),
		signPoint = { round(point.X), round(point.Y), round(point.Z) },
	},
	trainingSign = Config.FX.Treadmill.Sign,
	gamesBoard = gamesBoard,
}
built:Destroy()
fs.writeFile(args[2], serde.encode("json", out))
print(("%s: %d cercas, %d peças da máquina, %d da esteira"):format(args[2], #fences, #out.machine.blocks, #out.treadmill.blocks))
