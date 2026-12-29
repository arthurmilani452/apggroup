--[[
	Roda o PlotBuilder de verdade (ServerScriptService/Game/PlotBuilder.luau) no Lune, sem o Roblox.
	Usado pela prévia (plots.luau) e pelo teste (avenida/tests/plotbuilder_spec.luau).

	  local Shim = luau.load(fs.readFile("avenida/tools/preview/plotshim.luau"))()
	  local builder = Shim.Load({ Config = texto, Rng = texto, PlotBuilder = texto, ... })
	  local built = Shim.Build(builder, plotModel, índice, { House = 4, Fence = 3, Farm = 10, Pistons = { Ferro = 4 } })

	O que o shim põe no lugar do Roblox:
	- Instance, Vector3, CFrame, Color3, UDim, UDim2 e Enum vêm do @lune/roblox (as peças e a tela da esteira são instâncias de
	  verdade);
	- game:GetService("ReplicatedStorage") é uma pasta falsa: Shared.<Nome> vira um marcador que o require
	  resolve pelo texto do módulo; FindFirstChild("Models3D") devolve nil (sem modelos 3D: as peças valem) ou a pasta passada em Shim.Load(fontes, models);
	- o terreno passa por um "proxy" que dá WorldPosition/WorldCFrame às âncoras (o @lune/roblox não calcula
	  propriedades que não são gravadas no arquivo); o resto vai direto para a instância.
	Grupos de colisão são só o texto em CollisionGroup (o PhysicsService fica no Plots, que o shim não roda).
]]

local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local Shim = {}

-- o @lune/roblox não tem o Model:ScaleTo: o tamanho e o lugar de cada peça, em volta do WorldPivot (como o Roblox faz)
local function scaleTo(model: any, scale: number)
	local pivot, k = model.WorldPivot, scale / (model:GetAttribute("ShimScale") or 1)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			local rel = pivot:ToObjectSpace(d.CFrame)
			d.Size *= k
			d.CFrame = pivot * (rel - rel.Position + rel.Position * k)
		end
	end
	model:SetAttribute("ShimScale", scale)
end
pcall(roblox.implementMethod, "Model", "ScaleTo", scaleTo) -- cada teste carrega o seu shim no mesmo programa: da segunda vez ele já está lá

local MARK = {} -- metatable dos marcadores de módulo

local function marker(name: string): any
	return setmetatable({ Module = name }, MARK)
end

-- Carrega os módulos a partir dos textos (nome -> código). Devolve o PlotBuilder pronto e a função que carrega
-- qualquer outro módulo pelo nome (o mesmo Config que o PlotBuilder vê).
-- models (opcional): pasta Models3D de mentira (Instance Folder com modelos/peças) para testar a troca por 3D
function Shim.Load(sources: { [string]: string }, models: any?): any
	local cache: { [string]: any } = {}
	local shared = setmetatable({}, {
		__index = function(_, key)
			return marker(key)
		end,
	})
	local replicated = {
		Shared = shared,
		FindFirstChild = function(_, name)
			if name == "Models3D" then
				return models -- nil = sem Models3D: as peças valem
			end
			return nil
		end,
	}
	local fakeGame = {
		GetService = function(_, name: string)
			if name == "ReplicatedStorage" then
				return replicated
			end
			if name == "ServerStorage" then -- as esteiras dos níveis (Models): na prévia elas vêm na pasta de mentira de cima
				return { FindFirstChild = function()
					return nil
				end }
			end
			error("o shim do PlotBuilder não tem o serviço " .. name)
		end,
	}
	local load: (string) -> any
	local function req(target: any): any
		if type(target) == "table" and getmetatable(target) == MARK then
			return load(target.Module)
		end
		error("require no shim só aceita módulos de ReplicatedStorage.Shared: " .. tostring(target))
	end
	local env = setmetatable({
		game = fakeGame,
		script = { Parent = shared },
		require = req,
		Instance = roblox.Instance,
		Vector3 = roblox.Vector3,
		CFrame = roblox.CFrame,
		Color3 = roblox.Color3,
		UDim = roblox.UDim,
		UDim2 = roblox.UDim2,
		Enum = roblox.Enum,
		warn = function(...)
			print("[warn]", ...)
		end,
	}, { __index = _G })
	load = function(name: string): any
		if cache[name] == nil then
			local source = sources[name]
			if not source then
				error("o shim não tem o módulo " .. name)
			end
			cache[name] = luau.load(source, { debugName = name, environment = env })()
		end
		return cache[name]
	end
	return load("PlotBuilder"), load
end

-- Move uma peça e o que está soldado nela (como o Roblox faz ao mudar o CFrame de uma peça ancorada)
local function moveAssembly(root: any, target: any)
	local delta = target * root.CFrame:Inverse()
	for _, d in root:GetDescendants() do
		if d:IsA("BasePart") and d:FindFirstChildOfClass("WeldConstraint") then
			d.CFrame = delta * d.CFrame
		end
	end
	root.CFrame = target
end

-- Base sendo invadida, com as mesmas contas do Invasion: a porta gira DoorSwing graus para dentro, as travas
-- descem PistonSink da altura no Y local delas e as folhas do portão em blocos escancaram na dobradiça (o GateFX, já parado).
function Shim.Open(built: any, Config: any, GateRules: any?)
	local inv = Config.Invasion
	local door = built:FindFirstChild("Door")
	if door then
		local closed = door.CFrame
		local half = door.Size.X / 2
		moveAssembly(door, closed * roblox.CFrame.new(-half, 0, 0) * roblox.CFrame.Angles(0, math.rad(inv.DoorSwing), 0) * roblox.CFrame.new(half, 0, 0))
	end
	for _, child in built:GetChildren() do
		if child:IsA("BasePart") and string.match(child.Name, "^Piston%d+$") then
			moveAssembly(child, child.CFrame * roblox.CFrame.new(0, -child.Size.Y * inv.PistonSink, 0))
		end
	end
	local gate = built:FindFirstChild("Gate")
	if gate and not GateRules then -- lugar antigo: o portão quebrado sumia em transparência
		for _, part in Shim.Parts(gate) do
			part.Transparency = math.max(part.Transparency, Config.Gate.OpenTransparency)
		end
	elseif gate then
		local frame = gate.CFrame * roblox.CFrame.new(0, -gate.Size.Y / 2, 0)
		local heart = roblox.Vector3.zero
		for _, part in gate:GetChildren() do
			if part.Name == "Padlock" then
				heart = frame:PointToObjectSpace(part.CFrame.Position)
			end
		end
		local moves = Shim.GateMoves(Config, GateRules, gate:GetAttribute("Level"), { heart.X, heart.Y, heart.Z })
		for _, part in gate:GetChildren() do
			for _, move in if part:IsA("BasePart") then moves else {} do
				if move.label == part:GetAttribute("Leaf") then
					local p, o = move.pivot, move.offset or { 0, 0, 0 }
					local a = math.rad(move.deg)
					local turn = roblox.CFrame.Angles(if move.axis == "x" then a else 0, if move.axis == "y" then a else 0, if move.axis == "z" then a else 0)
					local step = roblox.CFrame.new(p[1] + o[1], p[2] + o[2], p[3] + o[3]) * turn * roblox.CFrame.new(-p[1], -p[2], -p[3])
					part.CFrame = frame * step * frame:Inverse() * part.CFrame
				end
			end
		end
	end
end

-- o portão arrombado e já parado, como o GateFX deixa na tela: os giros de cada rótulo, um depois do outro, no frame do portão (o formato dos
-- moves do main.js); heart = o meio do cadeado no desenho
function Shim.GateMoves(Config: any, GateRules: any, level: number, heart: { number }): { any }
	local S = Config.FX.Gate
	local tilt = S.Tilt[math.min(level, #S.Tilt)]
	local lift = math.max(0, 3.6 * math.sin(math.rad(tilt)) - 0.12)
	local x, y, z = GateRules.Flight(9, heart[2], S)
	local moves = {}
	for _, small in { "Folha", "Perto" } do
		table.insert(moves, { label = small .. "E", pivot = { -S.Hinge, S.Foot, 0 }, offset = { 0, lift, 0 }, axis = "z", deg = -tilt })
		table.insert(moves, { label = small .. "E", pivot = { -S.Hinge, 0, 0 }, axis = "y", deg = math.deg(GateRules.Turn(-1, S.Crooked)) })
		table.insert(moves, { label = small .. "D", pivot = { S.Hinge, 0, 0 }, axis = "y", deg = math.deg(GateRules.Turn(1, Config.PlotLook.GateLeaf.Stop[math.min(level, #Config.PlotLook.GateLeaf.Stop)])) })
	end
	for _, label in { "Cadeado", "Argola", "PertoCadeado", "PertoArgola" } do
		table.insert(moves, { label = label, pivot = heart, axis = "x", deg = -90 })
		table.insert(moves, { label = label, pivot = heart, offset = { x, y - heart[2], z }, axis = "y", deg = S.Lock.Yaw })
	end
	return moves
end

-- Proxy de uma instância: as chaves vão para a instância (métodos com o self certo); extra[chave] vem antes
local function proxy(inst: any, extra: { [string]: any }): any
	return setmetatable({}, {
		__index = function(_, key)
			if extra[key] ~= nil then
				return extra[key]
			end
			local value = inst[key]
			if type(value) == "function" then
				return function(_, ...)
					return value(inst, ...)
				end
			end
			return value
		end,
	})
end

-- O modelo do terreno visto pelo PlotBuilder: a peça Anchors e as Attachments com WorldPosition/WorldCFrame
function Shim.PlotProxy(plot: any): any
	local anchors = plot:FindFirstChild("Anchors")
	local anchorsProxy = anchors
		and proxy(anchors, {
			FindFirstChild = function(_, name: string)
				local att = anchors:FindFirstChild(name)
				if not att or not att:IsA("Attachment") then
					return att
				end
				local world = anchors.CFrame * att.CFrame
				return proxy(att, { WorldCFrame = world, WorldPosition = world.Position })
			end,
		})
	return proxy(plot, {
		FindFirstChild = function(_, name: string)
			if name == "Anchors" then
				return anchorsProxy
			end
			return plot:FindFirstChild(name)
		end,
	})
end

-- Monta a base do terreno com os níveis de `data` e põe a pasta Built no modelo (troca a anterior)
function Shim.Build(builder: any, plot: any, index: number, data: any): any
	local old = plot:FindFirstChild("Built")
	if old then
		old:Destroy()
	end
	local built = builder.Build(Shim.PlotProxy(plot), index, data)
	if built then
		built.Parent = plot
	end
	return built
end

local function isPart(inst: any): boolean
	return inst:IsA("BasePart")
end

-- Todas as peças de uma árvore (a própria raiz incluída, se for peça)
function Shim.Parts(root: any): { any }
	local list = {}
	if isPart(root) then
		table.insert(list, root)
	end
	for _, d in root:GetDescendants() do
		if isPart(d) then
			table.insert(list, d)
		end
	end
	return list
end

local function round(v: number, k: number): number
	return math.floor(v * k + 0.5) / k
end

-- Linha no formato do export.py: [forma, x, y, z, R00..R22, sx, sy, sz, cor 0xRRGGBB, material, transparência, sombra]
-- forma: 0 bola, 1 bloco, 2 cilindro, 3 cunha, 4 canto
function Shim.Row(part: any): { any }?
	if part.Transparency >= 0.999 then
		return nil
	end
	local shape = 1
	if part.ClassName == "WedgePart" then
		shape = 3
	elseif part.ClassName == "CornerWedgePart" then
		shape = 4
	elseif part.ClassName == "Part" then
		local s = part.Shape
		shape = if s == roblox.Enum.PartType.Ball then 0 elseif s == roblox.Enum.PartType.Cylinder then 2 else 1
	end
	local c = { part.CFrame:GetComponents() }
	local color = part.Color
	local hex = math.floor(color.R * 255 + 0.5) * 65536 + math.floor(color.G * 255 + 0.5) * 256 + math.floor(color.B * 255 + 0.5)
	local row: { any } = { shape }
	for i = 1, 3 do
		table.insert(row, round(c[i], 1000))
	end
	for i = 4, 12 do
		table.insert(row, round(c[i], 100000))
	end
	table.insert(row, round(part.Size.X, 1000))
	table.insert(row, round(part.Size.Y, 1000))
	table.insert(row, round(part.Size.Z, 1000))
	table.insert(row, hex)
	table.insert(row, part.Material.Name)
	table.insert(row, round(part.Transparency, 1000))
	table.insert(row, if part.CastShadow then 1 else 0)
	return row
end

-- Luzes (PointLight/SpotLight/SurfaceLight ligadas) no formato do export.py: [x, y, z, cor, alcance, brilho]
function Shim.Lights(root: any): { any }
	local list = {}
	for _, d in root:GetDescendants() do
		if (d:IsA("PointLight") or d:IsA("SpotLight") or d:IsA("SurfaceLight")) and d.Parent and d.Parent:IsA("BasePart") then
			local p = d.Parent.CFrame.Position
			local c = d.Color
			local hex = math.floor(c.R * 255 + 0.5) * 65536 + math.floor(c.G * 255 + 0.5) * 256 + math.floor(c.B * 255 + 0.5)
			table.insert(list, { round(p.X, 1000), round(p.Y, 1000), round(p.Z, 1000), hex, d.Range, d.Brightness })
		end
	end
	return list
end

return Shim
