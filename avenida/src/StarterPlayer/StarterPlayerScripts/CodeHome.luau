--[[
	CodeHome (ModuleScript em StarterPlayer > StarterPlayerScripts): os porquinhos da SENHA DO DIA em cima do cofre, na casa que está na tela
	(HomeLayout.Pigs; as cores no Config.DailyCode.Pigs). Só desenho, nesta tela: quais ela ganhou vem do atributo CodePig do terreno, que quem visita
	também vê. Depois do primeiro, os que faltam aparecem na sombra. O modelo é o Porquinho do Blender (três cores do mesmo) ou, sem ele, um de peças
	redondas do mesmo tamanho. Nada se mexe.
	  CodeHome.Start()
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Rules = require(Shared:WaitForChild("CodeRules"))
local HomeLayout = require(Shared:WaitForChild("HomeLayout"))
local FX = require(script.Parent:WaitForChild("FX"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))

local CodeHome = {}

local C = Config.DailyCode.Pigs
local NAVY, RED, INK = { 31, 42, 86 }, { 217, 48, 74 }, { 24, 24, 38 }
local OVAL, DISC = "Oval", "Disc" -- a bola esticada e o disco deitado
-- sem o modelo: { forma, largura, altura, fundo, x, y, z, cor } (sem cor = a do metal; "Light" = o metal mais claro). A origem no chão, a frente em -Z
local PIECES: { { any } } = {
	{ DISC, 1.16, 0.16, 1.16, 0, 0.08, 0, NAVY },
	{ OVAL, 1.12, 1.02, 1.02, 0, 0.64, 0.04 },
	{ OVAL, 0.88, 0.76, 0.76, 0, 1.17, -0.08 },
	{ OVAL, 0.32, 0.24, 0.34, -0.27, 0.22, -0.36 },
	{ OVAL, 0.32, 0.24, 0.34, 0.27, 0.22, -0.36 },
	{ OVAL, 0.24, 0.3, 0.14, -0.33, 1.49, -0.04 },
	{ OVAL, 0.24, 0.3, 0.14, 0.33, 1.49, -0.04 },
	{ OVAL, 0.42, 0.31, 0.24, 0, 1.11, -0.46, "Light" },
	{ OVAL, 0.08, 0.12, 0.06, -0.08, 1.11, -0.57, INK },
	{ OVAL, 0.08, 0.12, 0.06, 0.08, 1.11, -0.57, INK },
	{ OVAL, 0.11, 0.14, 0.08, -0.2, 1.31, -0.4, INK },
	{ OVAL, 0.11, 0.14, 0.08, 0.2, 1.31, -0.4, INK },
	{ OVAL, 0.66, 0.22, 0.12, 0, 0.66, -0.46, NAVY },
	{ DISC, 0.58, 0.06, 0.58, 0.05, 1.52, -0.02, NAVY },
	{ DISC, 0.41, 0.09, 0.41, 0.05, 1.58, -0.02, RED },
	{ DISC, 0.39, 0.22, 0.39, 0.05, 1.7, -0.02, NAVY },
}

local shown: { Folder: Folder, Link: RBXScriptConnection? }? = nil
local started = false

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

local function simple(k: number): Model
	local model = Instance.new("Model")
	for _, p in PIECES do
		local disc = p[1] == DISC
		local part = FX.Block(model, (if disc then Vector3.new(p[3], p[2], p[4]) else Vector3.new(p[2], p[3], p[4])) * k, if type(p[8]) == "table" then p[8] else NAVY, if disc then Enum.PartType.Cylinder else nil)
		part.Name = if type(p[8]) == "table" then "Fita" elseif p[8] then "Claro" else "Corpo"
		part.CFrame = CFrame.new(p[5] * k, p[6] * k, p[7] * k) * (if disc then CFrame.Angles(0, 0, math.rad(90)) else CFrame.identity)
		if not disc then
			local mesh = Instance.new("SpecialMesh")
			mesh.MeshType, mesh.Parent = Enum.MeshType.Sphere, part
		end
	end
	model.WorldPivot = CFrame.identity
	return model
end

-- o metal pinta só o corpo; na sombra, tudo fica da mesma cor
local function paint(model: Model, pig: string, got: boolean)
	local metal = rgb((C :: any)[pig])
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			local name = string.match(part.Name, "^%a+")
			if not got then
				part.Color, part.Material, part.Reflectance = rgb(C.Shadow), Enum.Material.SmoothPlastic, 0
			elseif name == "Corpo" or name == "Claro" then
				part.Color, part.Material = if name == "Claro" then metal:Lerp(Color3.new(1, 1, 1), 0.3) else metal, Enum.Material.Metal
			end
			part.CastShadow = false
		end
	end
end

local function clear()
	local old = shown
	shown = nil
	if old then
		if old.Link then
			old.Link:Disconnect()
		end
		old.Folder:Destroy()
	end
end

local function fill(folder: Folder, hall: CFrame, best: string?)
	folder:ClearAllChildren()
	for _, one in Rules.Shelf(best) do
		local at = (HomeLayout.Pigs :: any)[one.Pig]
		local ready = FX.Made("Porquinho")
		local model = ready or simple(at.Scale)
		if ready then
			model:ScaleTo(model:GetScale() * at.Scale)
		end
		model.Name = one.Pig
		paint(model, one.Pig, one.Got)
		model:PivotTo(hall * CFrame.new(at.X, at.Y, at.Z) * CFrame.Angles(0, math.rad(at.Yaw), 0))
		model.Parent = folder
	end
end

local function show(index: number, on: boolean)
	clear()
	local hall = if on then HomeInside.Frame(index) else nil
	local plots = Workspace:FindFirstChild("Plots")
	local plot = plots and plots:FindFirstChild("Plot" .. index)
	if not (hall and plot) then
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = "AvenidaCodeHome"
	local function read()
		local best = plot:GetAttribute("CodePig")
		fill(folder, hall, if type(best) == "string" then best else nil)
	end
	shown = { Folder = folder, Link = plot:GetAttributeChangedSignal("CodePig"):Connect(read) }
	read()
	folder.Parent = Workspace
end

function CodeHome.Start()
	if started then
		return
	end
	started = true
	HomeInside.Changed:Connect(show)
	local now = HomeInside.Now()
	if now then
		show(now, true)
	end
end

return CodeHome
