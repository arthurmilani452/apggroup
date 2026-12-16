--[[
	Swaps: troca a versão em blocos de cada objeto do mapa pelo modelo 3D do Blender.
	- O gerador marca cada objeto trocável como uma âncora: um Model com o atributo Model3D (nome do modelo em
	  ReplicatedStorage > Models3D), a peça fantasma Anchor (o ponto e o giro no chão, y = 0) e, se colide, a Hitbox.
	- Init troca já toda âncora cujo modelo está em Models3D (o Models roda antes e deixa tudo pronto). As outras
	  trocam quando o modelo chegar (Models3D.ChildAdded): um asset lento não deixa o objeto em blocos para sempre.
	  O Init não espera nada.
	- Apply põe o clone do modelo na âncora e esconde as peças em blocos. Só a Hitbox colide: o modelo é visual,
	  então sem modelo (ou com ele) a colisão do mapa é a mesma.
	- Cor por âncora: cada atributo Color_<Rótulo> (Color3) da âncora repinta, no clone, toda peça chamada <Rótulo>_...
	  (a carroceria de cada carro, a lixeira de cada zona, o ferro e a luz dos postes neon e dourados).
	- Transparência por âncora: cada atributo Alpha_<Rótulo> (número) deixa essas peças com essa Transparency (o vidro dos
	  interiores das lojas: o material Glass do Roblox só deixa ver o que tem atrás com Transparency acima de 0).
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Swaps = {}

-- âncoras sem modelo ainda: nome do modelo -> âncoras
local waiting: { [string]: { Model } } = {}

local function modelsFolder(): Folder
	local found = ReplicatedStorage:FindFirstChild("Models3D")
	if found and found:IsA("Folder") then
		return found
	end
	local created = Instance.new("Folder")
	created.Name = "Models3D"
	created.Parent = ReplicatedStorage
	return created
end

-- a origem do modelo: a peça Pivot; sem ela, o centro de baixo da caixa
local function origin(clone: Model): CFrame
	local pivot = clone:FindFirstChild("Pivot", true)
	if pivot and pivot:IsA("BasePart") then
		return pivot.CFrame
	end
	local box, size = clone:GetBoundingBox()
	return box * CFrame.new(0, -size.Y / 2, 0)
end

-- repinta as peças do clone pelos atributos Color_<Rótulo> da âncora e deixa transparentes as dos Alpha_<Rótulo> (o nome
-- da peça é <Rótulo>_<RRGGBB>[_<Material>])
local function recolor(anchor: Model, clone: Model)
	for key, value in anchor:GetAttributes() do
		local kind = string.sub(key, 1, 6)
		local isColor = kind == "Color_" and typeof(value) == "Color3"
		local isAlpha = kind == "Alpha_" and type(value) == "number"
		if isColor or isAlpha then
			local prefix = string.sub(key, 7) .. "_"
			for _, d in clone:GetDescendants() do
				if d:IsA("BasePart") and string.sub(d.Name, 1, #prefix) == prefix then
					if isColor then
						d.Color = value :: Color3
					else
						d.Transparency = math.clamp(value :: number, 0, 1)
					end
				end
			end
		end
	end
end

function Swaps.Apply(anchor: Model, template: Instance): Model?
	local ghost = anchor:FindFirstChild("Anchor")
	if not ghost or not ghost:IsA("BasePart") then
		return nil
	end
	local clone = template:Clone()
	if not clone:IsA("Model") then
		clone:Destroy()
		return nil
	end
	for _, d in clone:GetDescendants() do
		if d:IsA("LuaSourceContainer") then
			d:Destroy()
		end
	end
	clone.PrimaryPart = nil
	clone.WorldPivot = origin(clone)
	local pivot = clone:FindFirstChild("Pivot", true)
	if pivot then
		pivot:Destroy()
	end
	for _, d in clone:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
		end
	end
	recolor(anchor, clone)
	local scale = anchor:GetAttribute("Model3DScale")
	clone:ScaleTo(if type(scale) == "number" and scale > 0 then scale else 1)
	clone:PivotTo(ghost.CFrame)
	-- some a versão em blocos (menos a Hitbox, que colide, e a Anchor); o SurfaceGui continua na peça
	for _, d in anchor:GetDescendants() do
		if d:IsA("BasePart") and d.Name ~= "Hitbox" and d.Name ~= "Anchor" then
			d.Transparency = 1
			d.CastShadow = false
		end
	end
	clone.Name = "Model3D"
	clone.Parent = anchor
	anchor:SetAttribute("Swapped", true)
	return clone
end

local function swap(anchor: Model, template: Instance)
	local ok, err = pcall(Swaps.Apply, anchor, template)
	if not ok then
		warn("[Swaps] " .. anchor:GetFullName() .. " não trocou:", err)
	end
end

function Swaps.Init()
	local folder = modelsFolder()
	for _, d in Workspace:GetDescendants() do
		if d:IsA("Model") and d:GetAttribute("Swapped") ~= true then
			local name = d:GetAttribute("Model3D")
			if type(name) == "string" then
				local template = folder:FindFirstChild(name)
				if template then
					swap(d, template)
				else
					waiting[name] = waiting[name] or {}
					table.insert(waiting[name], d)
				end
			end
		end
	end
	-- modelo que chega depois: troca quando entrar (adiado um quadro, o Models ainda pinta o modelo logo depois do Parent)
	folder.ChildAdded:Connect(function(template: Instance)
		task.defer(function()
			local list = waiting[template.Name]
			if not list or template.Parent ~= folder then
				return
			end
			waiting[template.Name] = nil
			for _, anchor in list do
				if anchor.Parent and anchor:GetAttribute("Swapped") ~= true then
					swap(anchor, template)
				end
			end
		end)
	end)
end

return Swaps
