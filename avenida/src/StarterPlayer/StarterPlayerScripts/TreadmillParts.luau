--[[
	TreadmillParts (ModuleScript em StarterPlayer > StarterPlayerScripts): monta as coisas dos mini-jogos da esteira. Os desenhos são do
	Shared/TreadmillToys: o modelo do Blender, quando ele já chegou, ou as nossas peças. Quem usa: o TreadmillGames (o que vem pela lona e o placar), o
	TreadmillStage (o cenário dos quatro jogos novos) e o TreadmillPicker (o quadro dos seis botões).
	  Parts.Turn(rx, ry, rz) -> CFrame          o giro das nossas contas, em graus: Angles(0, ry, 0) * Angles(rx, 0, rz)
	  Parts.FromRows(rows) -> Model             uma lista de peças do TreadmillToys, com o pivô na origem dela
	  Parts.Make(thing) -> (Model, lift, scale) a coisa, com o pivô na origem do desenho, o quanto ela sobe e a escala que é o "1" dela
	  Parts.Sizes(model) -> Sizes               como cada peça é agora, para o Stretch
	  Parts.Stretch(model, sizes, pivot, x, y, z)   põe o modelo em pivot, esticado em cada eixo dele (as peças são malhas ou blocos: estica o tamanho)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Toys = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("TreadmillToys"))
local FX = require(script.Parent:WaitForChild("FX"))

local Parts = {}

export type Sizes = { { part: BasePart, size: Vector3, at: CFrame } }

function Parts.Turn(rx: number, ry: number, rz: number): CFrame
	return CFrame.Angles(0, math.rad(ry), 0) * CFrame.Angles(math.rad(rx), 0, math.rad(rz))
end

function Parts.FromRows(rows: { any }): Model
	local model = Instance.new("Model")
	for _, row in rows do
		local size = Vector3.new(row.Size[1], row.Size[2], row.Size[3])
		local round = row.Shape == "Ball"
		local even = round and size.X == size.Y and size.Y == size.Z
		local part = FX.Block(model, size, row.Color, if even then Enum.PartType.Ball elseif row.Shape == "Cylinder" then Enum.PartType.Cylinder else nil)
		if row.Neon then
			part.Material = Enum.Material.Neon
		end
		if round and not even then -- a bola do Roblox é sempre redonda: achatada, só com a malha
			local mesh = Instance.new("SpecialMesh")
			mesh.MeshType = Enum.MeshType.Sphere
			mesh.Parent = part
		end
		part.CFrame = CFrame.new(row.At[1], row.At[2], row.At[3]) * Parts.Turn(row.At[4], row.At[5], row.At[6])
	end
	model.WorldPivot = CFrame.identity
	return model
end

function Parts.Make(thing: string): (Model, number, number)
	local row = Toys.Models[thing]
	local model = if row then FX.Prop(row.Model) else nil
	if not (row and model) then
		return Parts.FromRows(Toys.Rows(thing)), 0, 1
	end
	local at = model:GetBoundingBox()
	local pivot = model:FindFirstChild("Pivot", true)
	if pivot and pivot:IsA("BasePart") then
		at = pivot.CFrame
		pivot:Destroy()
	end
	if row.Only then -- o modelo traz vários: fica só este
		for _, part in model:GetDescendants() do
			if part:IsA("BasePart") and string.sub(part.Name, 1, #row.Only) ~= row.Only then
				part:Destroy()
			end
		end
	end
	model.PrimaryPart = nil
	model.WorldPivot = at
	return model, row.Lift, model:GetScale() * row.Scale
end

function Parts.Sizes(model: Model): Sizes
	local list: Sizes, pivot = {}, model:GetPivot()
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			table.insert(list, { part = part, size = part.Size, at = pivot:ToObjectSpace(part.CFrame) })
		end
	end
	return list
end

-- quanto o eixo way de uma peça (no frame do modelo) estica
local function along(way: Vector3, k: Vector3): number
	return (way * k).Magnitude
end

function Parts.Stretch(model: Model, sizes: Sizes, pivot: CFrame, x: number, y: number, z: number)
	local k = Vector3.new(x, y, z)
	model.WorldPivot = pivot
	for _, row in sizes do
		local at = row.at
		row.part.Size = row.size * Vector3.new(along(at.XVector, k), along(at.YVector, k), along(at.ZVector, k))
		row.part.CFrame = pivot * (CFrame.new(at.Position * k) * at.Rotation)
	end
end

return Parts
