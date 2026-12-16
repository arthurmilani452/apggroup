--[[
	PlotBuilder: monta o visual do terreno (casa, porta, pistões, cofre, farm, cercado e portão).
	Tudo vai numa pasta "Built" dentro do modelo do terreno. Se existir um modelo em
	ReplicatedStorage > Models3D com o nome certo (Casa1..4, Cerca1..3, Farm, Cofre, Porta, Pistao<Id>),
	ele é usado no lugar das peças e fica pivotado na âncora.
	Quem usa é o Plots (Plots.Rebuild).
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local PlotBuilder = {}

local Look = Config.PlotLook
local Gap = Config.Plots.PieceGap

local function color(rgb: { number }): Color3
	return Color3.fromRGB(rgb[1], rgb[2], rgb[3])
end

local function material(name: string): Enum.Material
	return (Enum.Material :: any)[name] or Enum.Material.SmoothPlastic
end

local function newPart(parent: Instance, name: string, size: Vector3, cf: CFrame, rgb: { number }, mat: string, group: string?): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.Color = color(rgb)
	p.Material = material(mat)
	p.CollisionGroup = group or "Default"
	p.Parent = parent
	return p
end

local function groupName(kind: string, index: number): string
	return Config.Plots.Groups[kind] .. index
end

-- Modelo de Models3D (clone) pivotado em cf; nil se não existir. Peças ficam ancoradas e sem colisão se solid == false.
local function swapModel(name: string, cf: CFrame, parent: Instance, solid: boolean, group: string?): Instance?
	local folder = ReplicatedStorage:FindFirstChild("Models3D")
	local template = folder and folder:FindFirstChild(name)
	if not template then
		return nil
	end
	local clone = template:Clone()
	local parts: { BasePart } = {}
	if clone:IsA("BasePart") then
		table.insert(parts, clone)
	end
	for _, d in clone:GetDescendants() do
		if d:IsA("BasePart") then
			table.insert(parts, d)
		end
	end
	for _, p in parts do
		p.Anchored = true
		if not solid then
			p.CanCollide = false
		end
		if group then
			p.CollisionGroup = group
		end
	end
	if clone:IsA("Model") then
		clone:PivotTo(cf)
	elseif clone:IsA("BasePart") then
		clone.CFrame = cf
	end
	clone.Parent = parent
	return clone
end

-- Os melhores pistões primeiro, até o número de vagas (mesma regra da Formulas.Security)
local function topPistons(pistons: { [string]: number }, slots: number): { string }
	local list: { { id: string, points: number } } = {}
	for id, count in pistons do
		local def = Config.Pistons[id]
		if def and def.Enabled and count > 0 then
			for _ = 1, math.min(count, slots) do
				table.insert(list, { id = id, points = def.Points })
			end
		end
	end
	table.sort(list, function(a, b)
		if a.points ~= b.points then
			return a.points > b.points
		end
		return a.id < b.id
	end)
	local out = {}
	for i = 1, math.min(slots, #list) do
		out[i] = list[i].id
	end
	return out
end

local function houseLevel(data: any): number
	local level = math.floor(tonumber(data.House) or 1)
	local best = 1
	for n in Look.House do
		if n <= level and n > best then
			best = n
		end
	end
	return best
end

local function machineCount(farmLevel: number): number
	for _, row in Look.FarmMachines do
		if farmLevel >= row.From then
			return row.Count
		end
	end
	return 1
end

-- posição da âncora no espaço do terreno (X: tangente, Z: frente)
local function anchorLocal(base: CFrame, anchors: Instance, name: string): Vector3?
	local att = anchors:FindFirstChild(name)
	if not att or not att:IsA("Attachment") then
		return nil
	end
	return base:PointToObjectSpace(att.WorldPosition)
end

-- Casa: paredes, porta aberta no vão, telhado, janelas
local function buildHouse(built: Folder, base: CFrame, door: Vector3, lv: number)
	local look = Look.House[lv]
	local t = Look.Wall
	local dw, dh = Look.Door.Width, Look.Door.Height
	local W, D, H = look.W, look.D, look.H
	local front = door.Z -- z local da frente da casa
	local function wall(name: string, sx: number, sy: number, sz: number, x: number, y: number, z: number)
		newPart(built, name, Vector3.new(sx, sy, sz), base * CFrame.new(door.X + x, y, z), look.Wall, look.Material)
	end
	-- laterais ocupam o fundo todo; fundo e frente encaixam entre elas
	wall("WallL", t, H, D, -(W / 2 - t / 2), H / 2, front - D / 2)
	wall("WallR", t, H, D, W / 2 - t / 2, H / 2, front - D / 2)
	wall("WallBack", W - 2 * t, H, t, 0, H / 2, front - D + t / 2)
	local seg = (W - 2 * t - dw) / 2
	wall("WallFrontL", seg, H, t, -(dw / 2 + seg / 2), H / 2, front - t / 2)
	wall("WallFrontR", seg, H, t, dw / 2 + seg / 2, H / 2, front - t / 2)
	wall("Lintel", dw, H - dh, t, 0, dh + (H - dh) / 2, front - t / 2)
	-- piso do segundo andar
	if look.Floors >= 2 then
		local slab = Look.FloorSlab
		newPart(built, "Floor2", Vector3.new(W - 2 * t, slab, D - 2 * t), base * CFrame.new(door.X, H / 2, front - D / 2), look.Wall, look.Material)
	end
	-- telhado (apoiado em cima das paredes)
	local o = Look.RoofOverhang
	newPart(built, "Roof", Vector3.new(W + o * 2, Look.RoofThick, D + o * 2), base * CFrame.new(door.X, H + Look.RoofThick / 2, front - D / 2), look.Roof, look.RoofMaterial)
	-- janelas na frente, à esquerda da porta (os pistões ficam à direita)
	local ws = Look.Window.Size
	for floor = 1, look.Floors do
		local y = (floor - 1) * (H / look.Floors) + (H / look.Floors) * 0.55
		newPart(built, "Window" .. floor, Vector3.new(ws[1], ws[2], Look.Window.Thick), base * CFrame.new(door.X - (dw / 2 + seg / 2), y, front), Look.Window.Color, "Glass")
	end
end

local function buildDoor(built: Folder, base: CFrame, door: Vector3, index: number)
	local d = Look.Door
	local cf = base * CFrame.new(door.X, d.Height / 2, door.Z + d.Thick / 2 - 0.2)
	local part = newPart(built, "Door", Vector3.new(d.Width, d.Height, d.Thick), cf, d.Color, d.Material, groupName("Door", index))
	part:SetAttribute("PlotIndex", index)
	if swapModel("Porta", cf, built, false) then
		part.Transparency = 1
	end
end

local function buildPistons(built: Folder, base: CFrame, door: Vector3, data: any, slots: number)
	local pl = Look.Piston
	local size = Vector3.new(pl.Size[1], pl.Size[2], pl.Size[3])
	for k, id in topPistons(data.Pistons or {}, slots) do
		local x = door.X + Look.Door.Width / 2 + 0.8 + (k - 1) * pl.Gap
		local cf = base * CFrame.new(x, Gap + size.Y / 2, door.Z + size.Z / 2 - 0.1)
		local part = newPart(built, "Piston" .. k, size, cf, pl.Colors[id] or pl.Colors.Ferro, "Metal")
		part.CanCollide = false
		part:SetAttribute("PistonId", id)
		if swapModel("Pistao" .. id, cf, built, false) then
			part.Transparency = 1
		end
	end
end

local function buildVault(built: Folder, base: CFrame, vault: Vector3, index: number)
	local v = Look.Vault
	local size = Vector3.new(v.Size[1], v.Size[2], v.Size[3])
	local cf = base * CFrame.new(vault.X, Gap + size.Y / 2, vault.Z)
	local part = newPart(built, "Vault", size, cf, v.Color, v.Material)
	part:SetAttribute("PlotIndex", index)
	if swapModel("Cofre", cf, built, false) then
		part.Transparency = 1
	else
		-- mostrador no lado da porta (encaixado 0,05 na frente do cofre)
		newPart(built, "VaultDial", Vector3.new(1.2, 1.2, 0.2), cf * CFrame.new(0, 0, size.Z / 2 + 0.05), v.Dial, "SmoothPlastic")
	end
end

local function buildFarm(built: Folder, base: CFrame, farm: Vector3, farmLevel: number)
	local m = Look.Machine
	local count = machineCount(farmLevel)
	local offsets = { 0, -1, 1 }
	for k = 1, count do
		local cf = base * CFrame.new(farm.X, 0, farm.Z + offsets[k] * Look.FarmSpacing)
		local model = Instance.new("Model")
		model.Name = "FarmMachine" .. k
		if not swapModel("Farm", cf, model, true) then
			local body = Vector3.new(m.Body[1], m.Body[2], m.Body[3])
			local top = Vector3.new(m.Top[1], m.Top[2], m.Top[3])
			newPart(model, "Body", body, cf * CFrame.new(0, Gap + body.Y / 2, 0), m.BodyColor, "Metal")
			newPart(model, "Top", top, cf * CFrame.new(0, Gap + body.Y + top.Y / 2, 0), m.TopColor, "SmoothPlastic")
			newPart(model, "Lamp", Vector3.new(m.Lamp, m.Lamp, m.Lamp), cf * CFrame.new(0, Gap + body.Y + top.Y + m.Lamp / 2, 0), m.TopColor, "Neon")
		end
		model.Parent = built
	end
end

-- Cercado: fundo, laterais e frente com vão para o portão (que é uma peça à parte)
local function buildFence(built: Folder, base: CFrame, gate: Vector3, level: number, index: number)
	local row = Config.Fence[level]
	local look = Look.Fence[level]
	if not row or not look or row.Height <= 0 then
		return
	end
	local H, t = row.Height, Look.Wall
	local pw, pd = Config.Map.PlotWidth, Config.Map.PlotDepth
	local gw = Look.GateWidth
	local group = groupName("Gate", index)
	local decor = swapModel("Cerca" .. level, base, built, false)
	local function piece(name: string, sx: number, x: number, z: number, sz: number)
		local p = newPart(built, name, Vector3.new(sx, H, sz), base * CFrame.new(x, H / 2, z), look.Color, look.Material, group)
		if decor then
			p.Transparency = 1
		end
	end
	piece("FenceL", t, -(pw / 2 - t / 2), 0, pd)
	piece("FenceR", t, pw / 2 - t / 2, 0, pd)
	piece("FenceBack", pw - 2 * t, 0, -(pd / 2 - t / 2), t)
	local seg = pw / 2 - t - gw / 2
	piece("FenceFrontL", seg, -(gw / 2 + seg / 2), gate.Z, t)
	piece("FenceFrontR", seg, gw / 2 + seg / 2, gate.Z, t)
	local g = newPart(built, "Gate", Vector3.new(gw, H, t), base * CFrame.new(gate.X, H / 2, gate.Z), look.Gate, look.Material, group)
	g:SetAttribute("GatePlot", index)
end

-- Monta tudo e devolve a pasta Built (quem chama coloca no modelo)
function PlotBuilder.Build(plot: Model, index: number, data: any): Folder?
	local anchors = plot:FindFirstChild("Anchors")
	if not anchors or not anchors:IsA("BasePart") then
		warn("[PlotBuilder] terreno " .. index .. " sem Anchors")
		return nil
	end
	local base = (anchors :: BasePart).CFrame -- centro do terreno no chão, frente = +Z
	local doorPos = anchorLocal(base, anchors, "Door")
	local houseAnchor = anchors:FindFirstChild("House")
	local vaultPos = anchorLocal(base, anchors, "Vault")
	local farmPos = anchorLocal(base, anchors, "Farm")
	local gatePos = anchorLocal(base, anchors, "Gate")
	if not (doorPos and houseAnchor and houseAnchor:IsA("Attachment") and vaultPos and farmPos and gatePos) then
		warn("[PlotBuilder] terreno " .. index .. " sem todas as âncoras")
		return nil
	end

	local built = Instance.new("Folder")
	built.Name = "Built"
	local lv = houseLevel(data)
	local slots = Config.House[lv] and Config.House[lv].Slots or 1

	if not swapModel("Casa" .. lv, (houseAnchor :: Attachment).WorldCFrame, built, true) then
		buildHouse(built, base, doorPos, lv)
	end
	buildDoor(built, base, doorPos, index)
	buildPistons(built, base, doorPos, data, slots)
	buildVault(built, base, vaultPos, index)
	buildFarm(built, base, farmPos, math.floor(tonumber(data.Farm) or 1))
	buildFence(built, base, gatePos, math.floor(tonumber(data.Fence) or 0), index)
	return built
end

return PlotBuilder
