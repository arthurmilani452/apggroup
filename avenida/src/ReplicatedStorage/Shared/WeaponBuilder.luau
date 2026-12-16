--[[
	WeaponBuilder (ModuleScript em ReplicatedStorage > Shared)
	Monta as armas do jogo com peças simples e cores de brinquedo (nada de arma realista).

	MODELOS 3D DE VERDADE: coloque um Model (ou MeshPart) dentro de ReplicatedStorage > Models3D
	com o MESMO nome do ID da arma (Chinelo, TacoMadeira, PeDeCabra, Estilingue, TacoAluminio, Pistola).
	O jogo usa esse modelo no lugar das peças: ajusta o tamanho sozinho e encaixa na mão.
	Dica: armas de corpo a corpo ficam em pé (eixo Y); armas de longe apontam para a frente (-Z, o "Front" do Studio).
	Os modelos do Blender (avenida/art/blender) foram feitos nessas mesmas coordenadas, com a pega na origem:
	o LENGTH e o centro de cada montador são o maior lado e o centro da caixa deles (out/models.json),
	então o modelo entra exatamente onde foi desenhado.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local WeaponBuilder = {}

-- cores de brinquedo
local WOOD = Color3.fromRGB(196, 140, 78)
local WOOD_DARK = Color3.fromRGB(120, 78, 44)
local SILVER = Color3.fromRGB(205, 212, 222)
local YELLOW = Color3.fromRGB(255, 206, 54)
local RED = Color3.fromRGB(235, 64, 64)
local BLUE = Color3.fromRGB(61, 139, 255)
local PINK = Color3.fromRGB(255, 111, 181)
local TEAL = Color3.fromRGB(46, 230, 214)
local ORANGE = Color3.fromRGB(255, 159, 67)
local WHITE = Color3.fromRGB(245, 245, 250)

-- tamanho visual de cada arma (maior lado, em studs); só aparência, não é regra do jogo
local LENGTH: { [string]: number } = {
	Chinelo = 1.7,
	TacoMadeira = 3.6,
	PeDeCabra = 3.21,
	Estilingue = 2.2,
	TacoAluminio = 4.2,
	Pistola = 2.18,
}

local function part(parent: Instance, name: string, size: Vector3, cf: CFrame, color: Color3, material: Enum.Material?, shape: Enum.PartType?): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	if shape then
		p.Shape = shape
	end
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Massless = true
	p.Anchored = false
	p.Parent = parent
	return p
end

-- cilindro em pé (eixo Y); o Cylinder do Roblox nasce deitado no eixo X
local function post(parent: Instance, name: string, length: number, diameter: number, center: CFrame, color: Color3, material: Enum.Material?): Part
	return part(parent, name, Vector3.new(length, diameter, diameter), center * CFrame.Angles(0, 0, math.rad(90)), color, material, Enum.PartType.Cylinder)
end

-- cilindro deitado no eixo Z (apontando para a frente)
local function tube(parent: Instance, name: string, length: number, diameter: number, center: CFrame, color: Color3, material: Enum.Material?): Part
	return part(parent, name, Vector3.new(length, diameter, diameter), center * CFrame.Angles(0, math.rad(90), 0), color, material, Enum.PartType.Cylinder)
end

local function weldAll(model: Model, root: BasePart)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and d ~= root then
			local w = Instance.new("WeldConstraint")
			w.Part0 = root
			w.Part1 = d
			w.Parent = d
		end
	end
end

-- Usa um modelo 3D importado (Models3D) no lugar das peças, se existir
local function try3D(id: string, holder: Model, length: number, center: CFrame): boolean
	local folder = ReplicatedStorage:FindFirstChild("Models3D")
	local source = folder and folder:FindFirstChild(id)
	if not source then
		return false
	end
	local clone = source:Clone()
	local model: Model
	if clone:IsA("Model") then
		model = clone
	elseif clone:IsA("BasePart") then
		model = Instance.new("Model")
		clone.Parent = model
	else
		clone:Destroy()
		return false
	end
	local _, size = model:GetBoundingBox()
	local longest = math.max(size.X, size.Y, size.Z)
	if longest > 0 then
		model:ScaleTo(length / longest)
	end
	model:PivotTo(center)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = false
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
			d.Massless = true
		elseif d:IsA("Script") or d:IsA("LocalScript") then
			d:Destroy() -- nada de scripts vindos de modelos importados
		end
	end
	model.Name = "Model3D"
	model.Parent = holder
	-- esconde as peças feitas por código (o modelo 3D toma o lugar delas)
	for _, d in holder:GetChildren() do
		if d:IsA("BasePart") then
			d.Transparency = 1
		end
	end
	return true
end

-- Cada montador devolve (Handle, ponta da arma e centro do modelo 3D, ambos nas coordenadas do modelo).
local builders: { [string]: (Model) -> (BasePart, Vector3, CFrame) } = {}

builders.Chinelo = function(model)
	local handle = part(model, "Handle", Vector3.new(0.85, 0.2, 1.7), CFrame.new(), BLUE)
	part(model, "Insole", Vector3.new(0.7, 0.08, 1.55), CFrame.new(0, 0.13, 0), WHITE)
	part(model, "StrapL", Vector3.new(0.14, 0.14, 0.7), CFrame.new(-0.2, 0.3, -0.25) * CFrame.Angles(0, math.rad(25), 0), PINK)
	part(model, "StrapR", Vector3.new(0.14, 0.14, 0.7), CFrame.new(0.2, 0.3, -0.25) * CFrame.Angles(0, math.rad(-25), 0), PINK)
	return handle, Vector3.new(0, 0, -0.9), CFrame.new(0, 0.13, 0)
end

builders.TacoMadeira = function(model)
	local handle = post(model, "Handle", 1.4, 0.34, CFrame.new(), WOOD_DARK, Enum.Material.Wood)
	post(model, "Head", 2.2, 0.64, CFrame.new(0, 1.7, 0), WOOD, Enum.Material.Wood)
	part(model, "Knob", Vector3.new(0.4, 0.4, 0.4), CFrame.new(0, -0.7, 0), WOOD_DARK, Enum.Material.Wood, Enum.PartType.Ball)
	part(model, "Cap", Vector3.new(0.64, 0.64, 0.64), CFrame.new(0, 2.8, 0), WOOD, Enum.Material.Wood, Enum.PartType.Ball)
	return handle, Vector3.new(0, 2.8, 0), CFrame.new(0, 1.0, 0)
end

builders.PeDeCabra = function(model)
	local handle = post(model, "Handle", 3.0, 0.3, CFrame.new(0, 1.2, 0), RED, Enum.Material.SmoothPlastic)
	part(model, "Hook", Vector3.new(0.3, 0.3, 0.9), CFrame.new(0, 2.65, -0.3) * CFrame.Angles(math.rad(35), 0, 0), RED)
	part(model, "Claw", Vector3.new(0.3, 0.3, 0.6), CFrame.new(0, 2.95, -0.8) * CFrame.Angles(math.rad(-30), 0, 0), YELLOW)
	part(model, "Grip", Vector3.new(0.36, 0.9, 0.36), CFrame.new(0, 0.2, 0), YELLOW)
	return handle, Vector3.new(0, 3.0, -0.8), CFrame.new(0, 1.29, -0.34)
end

builders.Estilingue = function(model)
	local handle = part(model, "Handle", Vector3.new(0.3, 1.0, 0.3), CFrame.new(), WOOD_DARK, Enum.Material.Wood)
	part(model, "ForkL", Vector3.new(0.22, 1.0, 0.22), CFrame.new(-0.32, 0.85, 0) * CFrame.Angles(0, 0, math.rad(28)), WOOD, Enum.Material.Wood)
	part(model, "ForkR", Vector3.new(0.22, 1.0, 0.22), CFrame.new(0.32, 0.85, 0) * CFrame.Angles(0, 0, math.rad(-28)), WOOD, Enum.Material.Wood)
	part(model, "Band", Vector3.new(0.8, 0.07, 0.07), CFrame.new(0, 1.15, 0), PINK)
	part(model, "Pouch", Vector3.new(0.3, 0.2, 0.2), CFrame.new(0, 1.15, 0.12), TEAL)
	return handle, Vector3.new(0, 1.4, 0), CFrame.new(0, 0.46, 0.15)
end

builders.TacoAluminio = function(model)
	local handle = post(model, "Handle", 1.7, 0.36, CFrame.new(), SILVER, Enum.Material.Metal)
	post(model, "Head", 2.7, 0.74, CFrame.new(0, 2.0, 0), SILVER, Enum.Material.Metal)
	post(model, "StripeA", 0.14, 0.78, CFrame.new(0, 1.2, 0), YELLOW)
	post(model, "StripeB", 0.14, 0.78, CFrame.new(0, 1.55, 0), RED)
	part(model, "Cap", Vector3.new(0.74, 0.74, 0.74), CFrame.new(0, 3.35, 0), SILVER, Enum.Material.Metal, Enum.PartType.Ball)
	part(model, "Knob", Vector3.new(0.5, 0.5, 0.5), CFrame.new(0, -0.85, 0), YELLOW, nil, Enum.PartType.Ball)
	return handle, Vector3.new(0, 3.35, 0), CFrame.new(0, 1.2, 0)
end

builders.Pistola = function(model)
	local handle = part(model, "Handle", Vector3.new(0.5, 1.1, 0.65), CFrame.new(), ORANGE)
	part(model, "Body", Vector3.new(0.6, 0.65, 1.9), CFrame.new(0, 0.75, -0.5), TEAL)
	tube(model, "Barrel", 0.8, 0.32, CFrame.new(0, 0.78, -1.75), YELLOW)
	tube(model, "Tip", 0.12, 0.38, CFrame.new(0, 0.78, -2.18), RED)
	part(model, "Sight", Vector3.new(0.16, 0.2, 0.2), CFrame.new(0, 1.18, -1.2), PINK)
	return handle, Vector3.new(0, 0.78, -2.3), CFrame.new(0, 0.36, -0.65)
end

--[[ Monta a arma. Devolve (model, handle, muzzleAttachment).
	O Handle fica na origem; a ponta (Muzzle) marca de onde sai o rastro. ]]
function WeaponBuilder.Weapon(id: string): (Model, BasePart, Attachment)
	local build = builders[id] or builders.Pistola
	local model = Instance.new("Model")
	model.Name = id
	local handle, tip, center = build(model)

	local muzzle = Instance.new("Attachment")
	muzzle.Name = "Muzzle"
	muzzle.Position = handle.CFrame:PointToObjectSpace(tip)
	muzzle.Parent = handle

	if try3D(id, model, LENGTH[id] or 2, center) then
		handle.Transparency = 1
	end
	weldAll(model, handle)
	model.PrimaryPart = handle
	return model, handle, muzzle
end

return WeaponBuilder
