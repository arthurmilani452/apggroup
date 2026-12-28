--[[
	RideModel (ModuleScript em ReplicatedStorage > Shared): uma cópia de um veículo da corrida (Config.Rides), para o servidor soldar no boneco
	(Game/Rides) e para as telas mostrarem na dobra (RideFX), na cena de quem abriu (RideScene) e na garagem (RidePanel).
	  • RideModel.New(id, scale?) -> (Model, CFrame)   o modelo do Blender; sem ele (ID 0 ou não chegou), o de reserva: uma peça redonda por junta, com os
	      mesmos nomes. O CFrame é a origem do desenho: o chão no meio dele, a frente para -Z. Vale também para a "Caixa" (a da cena de quem abriu)
	  • RideModel.Label(part) -> string                a junta dela: a primeira parte do nome (<Junta>_<cor>)
	  • RideModel.Puppet(id, parent, scale?) -> Puppet uma cópia solta, só da tela, presa no lugar (quem a move é quem pediu):
	      puppet.Ride(raiz, feet, pose)  embaixo de uma pessoa: a raiz dela, a altura da raiz ao chão e a pose do RideMoves.Solve
	      puppet.Place(at, k?)           inteira, com a origem em `at`, k vezes o tamanho
	      puppet.Pose(at, size, moves, grow?)  cada junta num lugar: moves[junta] = o movimento dela no quadro do desenho; grow[junta] = quanto ela estica e
	                                     em volta de que ponto; size = quanto tudo estica em cada eixo, em volta da origem
	      puppet.Center()                quem for mover o Model pelo pivô (o tombo: FX.Toss) gira em volta do meio dela
	      puppet.Model, puppet.Middle e puppet.Size (o meio e o tamanho da caixa, vistos da origem)
	  • RideModel.NAME                                 como ele se chama dentro do personagem
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(script.Parent.Config)
local RideMovesKit = require(script.Parent.RideMovesKit)

local RideModel = { NAME = "Veiculo" }
local GLASS = 0.62 -- o vidro do Roblox é opaco em 0: assim aparece a lâmpada acesa lá dentro

local function blocks(id: string): Model
	local model = Instance.new("Model")
	local shape = RideMovesKit.Shape(id)
	for _, b in if shape then shape.Blocks else {} do
		local p = Instance.new("Part")
		p.Name = b.Name
		p.Size = Vector3.new(b.Size[1], b.Size[2], b.Size[3])
		p.CFrame = CFrame.new(b.At[1], b.At[2], b.At[3])
		p.Color = Color3.fromRGB(b.Color[1], b.Color[2], b.Color[3])
		p.Material = Enum.Material.SmoothPlastic
		p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery = true, false, false, false
		local round = Instance.new("SpecialMesh") -- uma bola esticada: de longe, já é a silhueta dele
		round.MeshType = Enum.MeshType.Sphere
		round.Parent = p
		p.Parent = model
	end
	return model
end

function RideModel.New(id: string, scale: number?): (Model, CFrame)
	local ride = Config.Rides.List[id]
	local folder = ReplicatedStorage:FindFirstChild("Models3D")
	local from = folder and folder:FindFirstChild(if ride then ride.Model else "Veic" .. id)
	local model = if from and from:IsA("Model") then from:Clone() else blocks(id)
	if scale and scale ~= 1 then
		model:ScaleTo(model:GetScale() * scale)
	end
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and string.match(d.Name, "_Glass$") then
			d.Transparency = GLASS
		end
	end
	local pivot = model:FindFirstChild("Pivot", true)
	if pivot and pivot:IsA("BasePart") then
		pivot.Transparency = 1
		return model, pivot.CFrame
	end
	return model, CFrame.identity
end

function RideModel.Label(part: Instance): string
	return string.match(part.Name, "^(.-)_%x%x%x%x%x%x") or part.Name
end

export type Grow = { By: Vector3, From: Vector3 }
export type Puppet = {
	Model: Model, Size: Vector3, Middle: Vector3, Ride: (CFrame, number, any) -> (), Place: (CFrame, number?) -> (), Center: () -> (),
	Pose: (CFrame, Vector3, { [string]: CFrame }, { [string]: Grow }?) -> (),
}

function RideModel.Puppet(id: string, parent: Instance?, scale: number?): Puppet
	local model, origin = RideModel.New(id, scale)
	local parts: { BasePart }, frames: { CFrame }, rels: { CFrame }, sizes: { Vector3 }, labels: { string } = {}, {}, {}, {}, {}
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored, d.CanCollide, d.CanTouch, d.CanQuery, d.CastShadow = true, false, false, false, false
			local rel = origin:ToObjectSpace(d.CFrame)
			table.insert(parts, d)
			table.insert(rels, rel)
			table.insert(sizes, d.Size)
			table.insert(labels, RideModel.Label(d))
			if d.Name ~= "Pivot" then
				local r, s = rel.Rotation, d.Size / 2
				local box = r.RightVector:Abs() * s.X + r.UpVector:Abs() * s.Y + r.LookVector:Abs() * s.Z
				low, high = low:Min(rel.Position - box), high:Max(rel.Position + box)
			end
		end
	end
	if #parts == 0 then
		low, high = Vector3.zero, Vector3.zero
	end
	model.Parent = parent
	local was: { Vector3 } = table.create(#parts, Vector3.one) -- quanto cada peça já está esticada, nos eixos dela
	local function sized(i: number, by: Vector3)
		if by ~= was[i] then
			was[i] = by
			parts[i].Size = sizes[i] * by
		end
	end
	local puppet = { Model = model, Size = high - low, Middle = (low + high) / 2 } :: any
	local function move()
		if model:IsDescendantOf(Workspace) then
			Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
		else -- dentro de uma janela (ViewportFrame)
			for i, part in parts do
				part.CFrame = frames[i]
			end
		end
	end
	function puppet.Ride(root: CFrame, feet: number, pose: any)
		local ground = CFrame.new(0, -feet, 0)
		for i, label in labels do
			frames[i] = root * (pose.Moves[label] or pose.Base) * ground * rels[i]
		end
		move()
	end
	function puppet.Place(at: CFrame, k: number?)
		local size = k or 1
		for i, rel in rels do
			frames[i] = at * (rel.Rotation + rel.Position * size)
			sized(i, Vector3.one * size)
		end
		move()
	end
	function puppet.Pose(at: CFrame, size: Vector3, moves: { [string]: CFrame }, grow: { [string]: Grow }?)
		for i, rel in rels do
			local label, by = labels[i], size
			local g = if grow then grow[label] else nil
			if g then
				rel = rel.Rotation + g.From + (rel.Position - g.From) * g.By
				by *= g.By
			end
			local cf = (moves[label] or CFrame.identity) * rel
			frames[i] = at * (cf.Rotation + cf.Position * size)
			local r = rel.Rotation -- a peça estica no eixo dela que está virado para lá
			sized(i, Vector3.new(r.XVector:Abs():Dot(by), r.YVector:Abs():Dot(by), r.ZVector:Abs():Dot(by)))
		end
		move()
	end
	function puppet.Center()
		model.PrimaryPart = nil
		model.WorldPivot = parts[1].CFrame * rels[1]:Inverse() * CFrame.new(puppet.Middle)
	end
	return puppet
end

return RideModel
