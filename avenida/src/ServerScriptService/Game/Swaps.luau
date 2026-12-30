--[[
	Swaps: troca a versão em blocos de cada objeto do mapa pelo modelo 3D do Blender.
	- O gerador marca cada objeto trocável como uma âncora: um Model com o atributo Model3D (nome do modelo em
	  ReplicatedStorage > Models3D), a peça fantasma Anchor (o ponto e o giro no chão, y = 0) e, se colide, a Hitbox.
	- Init troca já toda âncora cujo modelo está em Models3D (o Models roda antes e deixa tudo pronto). As outras
	  trocam quando o modelo chegar (Models3D.ChildAdded): um asset lento não deixa o objeto em blocos para sempre.
	  O Init não espera nada.
	- Apply põe o clone do modelo na âncora e apaga as peças em blocos que não servem para mais nada (CullRules.Leftover); as
	  que ainda seguram um letreiro, uma luz ou a colisão ficam escondidas. Só a Hitbox colide: o modelo é visual,
	  então sem modelo (ou com ele) a colisão do mapa é a mesma. A casca das lojas (Task 17) é a exceção: as paredes, o
	  piso e o telhado em blocos continuam colidindo, quase invisíveis (Config.Combat.WallModelAlpha, abaixo do
	  SeeThrough: golpe e tiro não passam, como antes), e o modelo da fachada as embrulha. O letreiro com o atributo BlockOnly
	  (as lojinhas: o modelo já traz o nome em letras 3D) some na troca.
	- Cor por âncora: cada atributo Color_<Rótulo> (Color3) da âncora repinta, no clone, toda peça chamada <Rótulo>_...
	  (a carroceria de cada carro, a lixeira de cada zona, o ferro e a luz dos postes neon e dourados).
	- Escala: o atributo Model3DScale é um número (a mesma escala nos 3 eixos, Model:ScaleTo) ou um Vector3, a escala de
	  cada eixo do frame do modelo (a cerca viva, o canteiro e a pedra esticam no tamanho do bloco, Task 19b).
	- Transparência por âncora: cada atributo Alpha_<Rótulo> (número) deixa essas peças com essa Transparency (o vidro dos
	  interiores das lojas: o material Glass do Roblox só deixa ver o que tem atrás com Transparency acima de 0).
	- Brilho por âncora: o atributo NeonDim (número, de 0 a 1) escurece todas as peças de Neon do clone, cada uma na cor dela (no Neon a
	  cor é a própria luz): a Cidade Neon com menos brilho sem trocar nenhum modelo. Vale depois dos Color_<Rótulo>.
	- Peças que se mexem (a roda-gigante, as pás do moinho, os ponteiros do relógio, a lona do trampolim): cada atributo
	  Pivot_<Rótulo> (Vector3: o ponto no frame do modelo, na escala 1) com o Axis_<Rótulo> (Vector3: o eixo) junta as
	  peças <Rótulo>_... do clone num Model filho chamado <Rótulo>, com o pivô no ponto (já na escala e no giro da âncora)
	  e o UpVector no eixo. A tela mexe só esse Model: Model:PivotTo(pivô * CFrame.Angles(0, a, 0)) gira em volta do eixo
	  (mão direita) e pivô * CFrame.new(0, d, 0) desliza ao longo dele. Quem mexe é a Vida no mapa (Spin, Clock) e o
	  trampolim; aqui só fica montado.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local ModelNames = require(ReplicatedStorage.Shared.ModelNames)
local ModelStore = require(ReplicatedStorage.Shared.ModelStore)
local CullRules = require(ReplicatedStorage.Shared.CullRules)

local Swaps = {}

-- âncoras sem modelo ainda: nome do modelo -> âncoras
local waiting: { [string]: { Model } } = {}

local function modelsFolder(place: Instance): Folder
	local found = place:FindFirstChild("Models3D")
	if found and found:IsA("Folder") then
		return found
	end
	local created = Instance.new("Folder")
	created.Name = "Models3D"
	created.Parent = place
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
	local dim = anchor:GetAttribute("NeonDim")
	if type(dim) == "number" then
		local k = math.clamp(dim, 0, 1)
		for _, d in clone:GetDescendants() do
			if d:IsA("BasePart") and d.Material == Enum.Material.Neon then
				local c = d.Color
				d.Color = Color3.new(c.R * k, c.G * k, c.B * k)
			end
		end
	end
end

-- escala o clone (ainda na origem dele) pelo Model3DScale: número, a mesma nos 3 eixos (ScaleTo); Vector3, cada eixo do
-- frame do modelo (a origem): o centro de cada peça vai junto e cada lado dela estica pelo eixo do modelo em que está (as
-- MeshParts do Blender vêm sem giro: lado X no X). Devolve a escala por eixo (para os pivôs das peças que se mexem)
local function scaleClone(clone: Model, scale: any): Vector3
	if typeof(scale) == "Vector3" and scale.X > 0 and scale.Y > 0 and scale.Z > 0 then
		local frame = clone.WorldPivot
		for _, d in clone:GetDescendants() do
			if d:IsA("BasePart") then
				local rel = frame:ToObjectSpace(d.CFrame)
				local size = d.Size
				d.Size = Vector3.new(
					size.X * (rel.RightVector * scale).Magnitude,
					size.Y * (rel.UpVector * scale).Magnitude,
					size.Z * (rel.LookVector * scale).Magnitude
				)
				d.CFrame = frame * CFrame.new(rel.Position * scale) * rel.Rotation
			end
		end
		return scale
	end
	local k = if type(scale) == "number" and scale > 0 then scale else 1
	clone:ScaleTo(k)
	return Vector3.one * k
end

-- o frame com a origem em `at` e o UpVector em `up` (de tamanho 1); o RightVector é o da âncora (ou a frente dela, se o
-- eixo for o lado), sem a parte no eixo
function Swaps.AxisFrame(at: Vector3, up: Vector3, frame: CFrame): CFrame
	local ref = frame.RightVector
	if math.abs(ref:Dot(up)) > 0.9 then
		ref = frame.LookVector
	end
	local right = (ref - up * ref:Dot(up)).Unit
	return CFrame.fromMatrix(at, right, up)
end

-- as peças que se mexem: um Model <Rótulo> por atributo Pivot_<Rótulo>, com as peças <Rótulo>_... do clone (já posto
-- no lugar e na escala) e o pivô no ponto, com o UpVector no eixo (Axis_<Rótulo>; sem ele, para cima)
local function movers(anchor: Model, clone: Model, frame: CFrame, scale: Vector3)
	for key, value in anchor:GetAttributes() do
		if string.sub(key, 1, 6) == "Pivot_" and typeof(value) == "Vector3" then
			local label = string.sub(key, 7)
			local prefix = label .. "_"
			local parts = {}
			for _, d in clone:GetDescendants() do
				if d:IsA("BasePart") and string.sub(d.Name, 1, #prefix) == prefix then
					table.insert(parts, d)
				end
			end
			if #parts > 0 then
				local axis = anchor:GetAttribute("Axis_" .. label)
				local up = if typeof(axis) == "Vector3" and axis.Magnitude > 1e-6 then axis.Unit else Vector3.yAxis
				local group = Instance.new("Model")
				group.Name = label
				for _, part in parts do
					part.Parent = group
				end
				group.WorldPivot = Swaps.AxisFrame(
					frame:PointToWorldSpace((value :: Vector3) * scale),
					frame:VectorToWorldSpace(up),
					frame
				)
				group.Parent = clone
			end
		end
	end
end

-- a peça em blocos `d` já não faz nada com o modelo no lugar?
local function leftover(d: BasePart): boolean
	local children = {}
	for _, child in d:GetChildren() do
		table.insert(children, child.ClassName)
	end
	return CullRules.Leftover({
		Name = d.Name,
		CanCollide = d.CanCollide,
		CanTouch = d.CanTouch,
		Attributes = d:GetAttributes(),
		Children = children,
	})
end

-- `d` é de outra âncora, posta dentro desta (o vendedor dentro do Ferro-Velho)? Ela troca por conta própria, na hora dela
local function inner(anchor: Instance, d: Instance): boolean
	local up = d.Parent
	while up and up ~= anchor do
		if up:GetAttribute("Model3D") ~= nil then
			return true
		end
		up = up.Parent
	end
	return false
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
	local scale = scaleClone(clone, anchor:GetAttribute("Model3DScale"))
	clone:PivotTo(ghost.CFrame)
	movers(anchor, clone, ghost.CFrame, scale)
	-- some a versão em blocos (menos a Hitbox, que colide, e a Anchor): a que sobrou sem função sai do mapa; a que segura um
	-- SurfaceGui, uma luz ou é procurada pelo jogo fica invisível. A peça em blocos
	-- que colide (a casca das lojas: paredes, piso, telhado) é a estrutura, que continua colidindo: fica quase invisível
	-- (WallModelAlpha, abaixo do SeeThrough), então golpe e tiro não passam por ela, como antes da troca
	for _, d in anchor:GetDescendants() do
		if d:IsA("SurfaceGui") and d:GetAttribute("BlockOnly") == true and not inner(anchor, d) then
			d:Destroy()
		end
	end
	for _, d in anchor:GetDescendants() do
		if d:IsA("BasePart") and d.Name ~= "Hitbox" and d.Name ~= "Anchor" and not inner(anchor, d) then
			if leftover(d) then
				d:Destroy() -- o jogo não usa streaming: cada peça escondida ficaria na memória de todo celular
			else
				d.Transparency = if d.CanCollide then Config.Combat.WallModelAlpha else 1
				d.CastShadow = false
			end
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

-- o cenário e o que vem depois ficam na pasta do servidor, e no mapa todo mundo os vê. O resto do que só o servidor tem (o miolo do Banco) continua em blocos até
-- alguém o emprestar às telas (o Cofrao, no golpe)
local function ours(name: string): boolean
	return ModelNames.Scenery(name) or ModelNames.Late(name)
end

function Swaps.Init()
	for _, d in Workspace:GetDescendants() do
		if d:IsA("Model") and d:GetAttribute("Swapped") ~= true then
			local name = d:GetAttribute("Model3D")
			if type(name) == "string" then
				local template = if ours(name) or ModelStore.Here(name) then ModelStore.Find(name) else nil
				if template then
					swap(d, template)
				else
					waiting[name] = waiting[name] or {}
					table.insert(waiting[name], d)
				end
			end
		end
	end
	-- modelo que chega depois: troca quando entrar (adiado um quadro, o Models ainda pinta o modelo logo depois do Parent). O cenário entra na pasta do
	-- servidor; o que as telas também usam, na delas
	for _, place in { ReplicatedStorage :: Instance, ServerStorage } do
		local folder = modelsFolder(place)
		folder.ChildAdded:Connect(function(template: Instance)
			task.defer(function()
				local list = waiting[template.Name]
				if not list or template.Parent ~= folder or (place == ServerStorage and not ours(template.Name)) then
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
end

return Swaps
