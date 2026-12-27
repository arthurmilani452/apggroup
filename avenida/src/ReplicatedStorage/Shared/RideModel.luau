--[[
	RideModel (ModuleScript em ReplicatedStorage > Shared): uma cópia de um veículo da corrida (Config.Rides), para o servidor soldar no boneco
	(Game/Rides) e para as telas mostrarem na dobra (RideFX), na cena de quem abriu (RideScene) e na garagem (RidePanel).
	  • RideModel.New(id, scale?) -> (Model, CFrame)   o modelo do Blender; sem ele (ID 0 ou não chegou), o de reserva: uma peça redonda por junta, com os
	      mesmos nomes. O CFrame é a origem do desenho: o chão no meio dele, a frente para -Z
	  • RideModel.NAME                                 como ele se chama dentro do personagem
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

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
	local from = ride and folder and folder:FindFirstChild(ride.Model)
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

return RideModel
