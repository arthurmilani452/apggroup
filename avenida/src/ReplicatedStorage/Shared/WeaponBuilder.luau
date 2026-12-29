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
	VISUAIS RAROS: Weapon(id, "RaraPastel") troca só a cara da arma (veja LOOKS, mais embaixo).
	OS OITO DEGRAUS (Shared/LevelBook.Ores): Weapon(id, visual, degrau) usa o modelo Arma<Id><degrau> ("ArmaTacoMadeira5", de ouro) quando ele existe; os tamanhos e
	os centros deles estão no Shared/ArmShapes. Sem ele, é a arma de sempre pintada com as cores do minério. O visual raro manda em tudo. O Soco é a luva: a tela a
	prende na mão (WeaponFX), e ela não é uma ferramenta.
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
	LancaRede = 2.8,
	EscopetaEspuma = 3.3,
	BazucaGrana = 3.7,
	Soco = 1.2,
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

-- o modelo do Blender com esse nome: o que todas as telas têm ou, no servidor, o que fica guardado só nele (os degraus: ModelNames.ServerOnly)
local function sourceOf(name: string): Instance?
	local folder = ReplicatedStorage:FindFirstChild("Models3D")
	local found = folder and folder:FindFirstChild(name)
	if not found and string.match(name, "^Arma%u") then
		local hidden = game:GetService("ServerStorage"):FindFirstChild("Models3D") -- (na tela de um jogador ele é sempre vazio)
		found = hidden and hidden:FindFirstChild(name)
	end
	return found
end

-- Usa um modelo 3D importado (Models3D) no lugar das peças, se existir
local function try3D(id: string, holder: Model, length: number, center: CFrame): boolean
	local source = sourceOf(id)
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

---------------------------------------------------------------------
-- As três de zoeira e a luva: a versão feita por código, enquanto o modelo não chega. Nas mesmas linhas dos visuais raros (LOOKS); uma cor "@1", "@2" ou "@3" é a do
-- minério (o corpo, a clara e a escura). Tip = o cano; Grip = o tamanho da pega, que fica na origem
---------------------------------------------------------------------
type Shape = { Tip: { number }, Grip: { number }, Center: { number }, Parts: { any } }
local SHAPES: { [string]: Shape } = {
	-- (a boca e a mão de apoio são as do art/blender/ArmasMinerioTiro.py: o modelo entra sem ninguém sentir)
	-- o canhãozinho de boca larga: o tubo gordo, a corda enrolada em cima e a rede aparecendo na boca
	LancaRede = { Tip = { 0, 0.86, -2.05 }, Grip = { 0.42, 1, 0.56 }, Center = { 0, 0.5, -0.65 }, Parts = {
		{ "Bar", "Pega_@3", 0.42, { 0, 0.6, -0.02 }, { 0, -0.5, 0.18 } },
		{ "Bar", "Tubo_@1", 0.66, { 0, 0.86, 0.52 }, { 0, 0.86, -1.25 } },
		{ "Egg", "Fundo_@2", { 0.7, 0.7, 0.46 }, { 0, 0.86, 0.52 } },
		{ "Bar", "Boca_@2", 0.9, { 0, 0.86, -1.2 }, { 0, 0.86, -1.6 } },
		{ "Bar", "Boca_@3", 1.06, { 0, 0.86, -1.52 }, { 0, 0.86, -1.7 } },
		{ "Egg", "Rede_F3EBDC", { 0.8, 0.8, 0.66 }, { 0, 0.86, -1.72 } },
		{ "Rod", "Corda_FF8A2B", { 0.8, 0.07 }, { 0, 0.86, -1.82 } },
		{ "Rod", "Corda_FF8A2B", { 0.8, 0.07 }, { 0, 0.86, -1.82 }, { 0, 0, 90 } },
		{ "Rod", "Carretel_@3", { 0.52, 0.5 }, { 0, 1.3, -0.12 }, { 0, 0, 90 } },
		{ "Rod", "Carretel_FF8A2B", { 0.62, 0.34 }, { 0, 1.3, -0.12 }, { 0, 0, 90 } },
		{ "Bar", "Punho_@3", 0.3, { 0, 0.7, -1 }, { 0, 0.22, -1.04 } },
	} },
	-- a espingarda de espuma: dois canos, a garrafa de sabão em cima e a coronha gorda
	EscopetaEspuma = { Tip = { 0, 0.8, -2.2 }, Grip = { 0.4, 0.95, 0.5 }, Center = { 0, 0.5, -0.6 }, Parts = {
		{ "Bar", "Pega_@3", 0.42, { 0, 0.5, -0.04 }, { 0, -0.48, 0.2 } },
		{ "Pod", "Coronha_@3", 0.56, { 0, 0.62, 0 }, { 0, 0.5, 1.02 } },
		{ "Box", "Caixa_@1", { 0.6, 0.6, 1.1 }, { 0, 0.74, -0.4 } },
		{ "Bar", "Cano_@1", 0.38, { 0.2, 0.82, -0.85 }, { 0.2, 0.82, -2.0 } },
		{ "Bar", "Cano_@1", 0.38, { -0.2, 0.82, -0.85 }, { -0.2, 0.82, -2.0 } },
		{ "Bar", "Bico_@2", 0.52, { 0.21, 0.82, -1.9 }, { 0.21, 0.82, -2.16 } },
		{ "Bar", "Bico_@2", 0.52, { -0.21, 0.82, -1.9 }, { -0.21, 0.82, -2.16 } },
		{ "Egg", "Espuma_F1EEFA", { 0.5, 0.44, 0.36 }, { 0.1, 0.88, -2.14 } },
		{ "Egg", "Garrafa_7FD6FF", { 0.54, 0.52, 0.98 }, { 0, 1.22, -0.42 } },
		{ "Egg", "Espuma_F1EEFA", { 0.42, 0.4, 0.42 }, { 0, 1.3, -0.86 } },
		{ "Egg", "Tampa_FF8A2B", { 0.34, 0.34, 0.3 }, { 0, 1.22, 0.1 } },
		{ "Pod", "Bomba_FF8A2B", 0.5, { 0, 0.56, -0.86 }, { 0, 0.56, -1.66 } },
	} },
	-- a bazuca: o tubão que vai no ombro, os aros, a moeda do lado e as notas aparecendo na boca
	BazucaGrana = { Tip = { 0, 1, -2.25 }, Grip = { 0.42, 1, 0.52 }, Center = { 0, 0.62, -0.45 }, Parts = {
		{ "Bar", "Pega_@3", 0.42, { 0, 0.7, -0.02 }, { 0, -0.5, 0.16 } },
		{ "Bar", "Tubo_@1", 0.8, { 0, 1, 1.15 }, { 0, 1, -1.72 } },
		{ "Bar", "Aro_@2", 1, { 0, 1, -1.6 }, { 0, 1, -1.94 } },
		{ "Bar", "Aro_@2", 0.94, { 0, 1, 1 }, { 0, 1, 1.3 } },
		{ "Bar", "Faixa_63B96A", 0.86, { 0, 1, -0.7 }, { 0, 1, -1.2 } },
		{ "Bar", "Faixa_F6E3A8", 0.89, { 0, 1, -0.89 }, { 0, 1, -1.01 } },
		{ "Rod", "Moeda_FFC83D", { 0.6, 0.92 }, { 0, 1, 0.35 }, { 0, 0, 90 } },
		{ "Box", "Nota_84D880", { 0.6, 0.26, 0.5 }, { 0.02, 1.12, -2.0 }, { 14, 8, 6 } },
		{ "Box", "Nota_4AB05C", { 0.54, 0.22, 0.46 }, { -0.04, 0.86, -1.98 }, { -10, -10, -8 } },
		{ "Bar", "Punho_@3", 0.3, { 0, 0.7, -0.96 }, { 0, -0.1, -1.02 } },
		{ "Box", "Mira_FF8A2B", { 0.14, 0.32, 0.46 }, { 0, 1.52, -0.2 } },
	} },
	-- a luva de boxe: o punho fechado para a frente (-Z), o polegar e o cano que cobre o pulso
	Soco = { Tip = { 0, 0, -0.6 }, Grip = { 0.2, 0.2, 0.2 }, Center = { 0, 0, -0.05 }, Parts = {
		{ "Egg", "Luva_@1", { 1.04, 1.0, 1.02 }, { 0, 0.02, -0.12 } },
		{ "Egg", "Luva_@2", { 0.86, 0.5, 0.56 }, { 0, 0.22, -0.34 } },
		{ "Egg", "Dedao_@1", { 0.4, 0.4, 0.62 }, { -0.44, 0.2, -0.04 } },
		{ "Bar", "Cano_@3", 0.94, { 0, 0, 0.26 }, { 0, 0, 0.52 } },
		{ "Bar", "Friso_@2", 1.0, { 0, 0, 0.42 }, { 0, 0, 0.5 } },
	} },
}

---------------------------------------------------------------------
-- As armas raras: outra cara para a mesma arma (a força, o alcance e a pega são os da base)
---------------------------------------------------------------------
-- Length e Center = o maior lado e o centro da caixa do modelo do Blender (art/blender/ArmasRaras.py, out/models.json).
-- Parts = a versão feita por código, enquanto o modelo não foi enviado: até 14 peças redondas, nas mesmas coordenadas. O nome de cada uma é o das
-- peças do Blender (rótulo, cor e, se acende, o Neon); no estilingue, Band, Pouch e Stone são os que o WeaponFX esconde quando estica o elástico.
--   { "Egg", nome, { x, y, z }, { lugar }, { giro }? }   um ovo (a bola esticada)
--   { "Box", nome, { x, y, z }, { lugar }, { giro }? }   uma caixa
--   { "Rod", nome, { grossura, altura }, { lugar }, { giro }? }   um cilindro em pé
--   { "Bar", nome, grossura, { de }, { até } }   um cilindro de um ponto ao outro ("Pod": um ovo comprido)
type Look = { Base: string, Length: number, Center: { number }, Parts: { any } }
local LOOKS: { [string]: Look } = {
	-- o pastel de vento: a meia-lua mordida, a borda, o queijo, a azeitona e o guardanapo
	RaraPastel = { Base = "Chinelo", Length = 2.166, Center = { 0.235, -0.189, -0.133 }, Parts = {
		{ "Egg", "Massa_F4B23C", { 1.3, 0.64, 1.5 }, { 0.1, 0, -0.38 }, { 0, -12, 0 } },
		{ "Egg", "Borda_FFCF6B", { 0.36, 0.17, 0.4 }, { 0.62, 0, 0.14 } },
		{ "Egg", "Borda_FFCF6B", { 0.36, 0.17, 0.4 }, { 0.82, 0, -0.16 } },
		{ "Egg", "Borda_FFCF6B", { 0.36, 0.17, 0.4 }, { 0.88, 0, -0.5 } },
		{ "Egg", "Borda_FFCF6B", { 0.36, 0.17, 0.4 }, { 0.78, 0, -0.84 } },
		{ "Egg", "Queijo_FFD23C", { 0.76, 0.4, 0.34 }, { 0.02, -0.02, -1.0 } },
		{ "Egg", "Queijo_FFD23C", { 0.2, 0.7, 0.18 }, { -0.16, -0.36, -1.02 } },
		{ "Egg", "Queijo_FFD23C", { 0.18, 0.5, 0.17 }, { 0.12, -0.28, -1.05 } },
		{ "Egg", "Azeitona_7FAE2B", { 0.28, 0.26, 0.28 }, { 0.02, 0.09, -1.09 } },
		{ "Egg", "Papel_E8433F", { 1.16, 0.62, 0.56 }, { 0.14, 0, 0.17 }, { 0, -10, 0 } },
		{ "Egg", "Papel_FFF8EC", { 1.12, 0.6, 0.6 }, { 0.1, 0, 0.27 }, { 0, -10, 0 } },
		{ "Egg", "Papel_FFF8EC", { 0.56, 0.28, 0.98 }, { 0, 0, 0.46 } },
	} },
	-- o picolé gigante: três sabores, os olhos de chiclete e o palito
	RaraPicole = { Base = "TacoMadeira", Length = 3.985, Center = { -0.032, 1.192, -0.086 }, Parts = {
		{ "Box", "Palito_F0C488", { 0.4, 1.3, 0.27 }, { 0, 0.05, 0 } },
		{ "Rod", "Palito_F0C488", { 0.4, 0.268 }, { 0, -0.6, 0 }, { 90, 0, 0 } },
		{ "Box", "Gelo_35A7FF", { 1.24, 0.66, 0.62 }, { 0, 1.0, 0 } },
		{ "Box", "Gelo_FFF3DE", { 1.3, 1.0, 0.7 }, { 0, 1.76, 0 } },
		{ "Egg", "Gelo_FFF3DE", { 0.44, 0.6, 0.7 }, { 0.36, 1.24, 0 } },
		{ "Rod", "Gelo_FF4F7E", { 1.36, 0.76 }, { 0, 2.5, 0 }, { 90, 0, 0 } },
		{ "Egg", "Gelo_FF4F7E", { 0.4, 0.8, 0.78 }, { -0.46, 2.12, 0 } },
		{ "Egg", "Gelo_FF4F7E", { 0.36, 0.5, 0.78 }, { 0.42, 2.14, 0 } },
		{ "Egg", "Chiclete_FFF8EC", { 0.36, 0.36, 0.36 }, { -0.25, 2.06, -0.42 } },
		{ "Egg", "Chiclete_FFF8EC", { 0.4, 0.4, 0.4 }, { 0.2, 1.84, -0.42 } },
		{ "Egg", "Pupila_2A2233", { 0.2, 0.2, 0.14 }, { -0.2, 2.09, -0.56 } },
		{ "Egg", "Pupila_2A2233", { 0.22, 0.22, 0.14 }, { 0.15, 1.79, -0.58 } },
		{ "Egg", "Boca_7A2B3A", { 0.52, 0.11, 0.12 }, { 0.02, 1.52, -0.35 }, { 0, 0, -8 } },
	} },
	-- o chinelo em brasa: a sola de carvão com o fogo no meio, as chamas na ponta e a tira de ferro
	RaraBrasa = { Base = "Chinelo", Length = 1.945, Center = { 0.005, 0.339, -0.137 }, Parts = {
		{ "Rod", "Carvao_33283A", { 0.86, 0.24 }, { 0, 0, -0.4 } },
		{ "Rod", "Carvao_33283A", { 0.78, 0.24 }, { 0, 0, 0.44 } },
		{ "Box", "Carvao_4B3B4C", { 0.7, 0.23, 0.9 }, { 0, 0, 0.02 } },
		{ "Rod", "Fogo_FF8A1E_Neon", { 0.92, 0.08 }, { 0, 0, -0.4 } },
		{ "Rod", "Fogo_FF8A1E_Neon", { 0.84, 0.08 }, { 0, 0, 0.44 } },
		{ "Box", "Fogo_FF8A1E_Neon", { 0.76, 0.08, 0.9 }, { 0, 0, 0.02 } },
		{ "Egg", "Chama_FF4B1F", { 0.46, 0.98, 0.42 }, { 0, 0.34, -0.86 }, { -32, 0, 6 } },
		{ "Egg", "Chama_FF8A1E", { 0.34, 0.74, 0.32 }, { -0.32, 0.26, -0.74 }, { -30, 0, 26 } },
		{ "Egg", "Chama_FF8A1E", { 0.32, 0.66, 0.3 }, { 0.34, 0.22, -0.72 }, { -30, 0, -26 } },
		{ "Egg", "Lingua_FFB31F_Neon", { 0.3, 0.62, 0.45 }, { 0, 0.24, -0.82 }, { -32, 0, 6 } },
		{ "Egg", "Pino_AEB6C8", { 0.24, 0.26, 0.24 }, { 0, 0.3, -0.4 } },
		{ "Bar", "Elo_AEB6C8", 0.13, { 0.03, 0.34, -0.4 }, { 0.3, 0.38, -0.05 } },
		{ "Bar", "Elo_AEB6C8", 0.13, { -0.03, 0.34, -0.4 }, { -0.3, 0.38, -0.05 } },
	} },
	-- a cabra da peste: a pega de couro, o casco embaixo, o pescoço, a cara branca, os chifrões e o chapéu
	RaraCabra = { Base = "PeDeCabra", Length = 3.884, Center = { -0.002, 1.342, -0.298 }, Parts = {
		{ "Bar", "Cabo_A8552D", 0.34, { 0, -0.25, 0 }, { 0, 1.1, 0 } },
		{ "Egg", "Casco_3A2A30", { 0.46, 0.5, 0.52 }, { 0, -0.36, -0.05 } },
		{ "Egg", "Pelo_FFC634", { 0.76, 1.6, 0.8 }, { 0, 1.7, 0.06 } },
		{ "Egg", "Lenco_E5383B", { 0.88, 0.36, 0.9 }, { 0, 1.36, 0.02 } },
		{ "Egg", "Pelo_FFC634", { 0.78, 0.74, 0.96 }, { 0, 2.48, -0.14 } },
		{ "Egg", "Pelo_FFF8EC", { 0.5, 0.46, 0.84 }, { 0, 2.2, -0.8 }, { -24, 0, 0 } },
		{ "Egg", "Barba_FFE08A", { 0.24, 0.62, 0.24 }, { 0, 1.8, -0.88 }, { 10, 0, 0 } },
		{ "Pod", "Chifre_8A5638", 0.42, { 0.02, 2.62, 0.0 }, { 1.02, 3.1, 0.5 } },
		{ "Pod", "Chifre_5B3326", 0.32, { 0.8, 3.2, 0.5 }, { 1.16, 2.24, 0.0 } },
		{ "Pod", "Chifre_8A5638", 0.42, { -0.02, 2.62, 0.0 }, { -1.02, 3.1, 0.5 } },
		{ "Pod", "Chifre_5B3326", 0.32, { -0.8, 3.2, 0.5 }, { -1.16, 2.24, 0.0 } },
		{ "Egg", "Olho_FF5A1F_Neon", { 0.16, 0.24, 0.24 }, { 0.34, 2.58, -0.4 } },
		{ "Egg", "Olho_FF5A1F_Neon", { 0.16, 0.24, 0.24 }, { -0.34, 2.58, -0.4 } },
		{ "Egg", "Chapeu_7A3A22", { 0.86, 0.6, 0.3 }, { 0, 2.96, -0.2 }, { -14, 0, 7 } },
	} },
	-- o Via Láctea: o cabo de noite, o planeta de anel, os braços, a estrela e a lua, o elástico de luz
	RaraGalaxia = { Base = "Estilingue", Length = 2.637, Center = { 0.016, 0.678, 0 }, Parts = {
		{ "Bar", "Noite_4A2AA8", 0.35, { 0, -0.5, 0 }, { 0, 0.6, 0 } },
		{ "Egg", "Noite_D45BE8", { 0.42, 0.38, 0.42 }, { 0, -0.5, 0 } },
		{ "Egg", "Planeta_FFB56B", { 0.7, 0.7, 0.7 }, { 0, 0.82, 0 } },
		{ "Rod", "Anel_FFE28A", { 1.4, 0.05 }, { 0, 0.82, 0 }, { 16, 0, -20 } },
		{ "Pod", "Noite_7B3FE4", 0.36, { 0.06, 0.8, 0 }, { 0.66, 1.32, 0.03 } },
		{ "Pod", "Noite_7B3FE4", 0.36, { -0.06, 0.8, 0 }, { -0.66, 1.32, 0.03 } },
		{ "Pod", "Noite_D45BE8", 0.34, { 0.5, 1.02, 0.03 }, { 0.5, 1.8, 0.05 } },
		{ "Pod", "Noite_D45BE8", 0.34, { -0.5, 1.02, 0.03 }, { -0.5, 1.8, 0.05 } },
		{ "Egg", "Estrela_FFE28A", { 0.44, 0.44, 0.22 }, { -0.5, 1.76, 0.05 } },
		{ "Egg", "Lua_FFE28A", { 0.34, 0.46, 0.2 }, { 0.5, 1.76, 0.05 }, { 0, 0, -24 } },
		{ "Bar", "Band_6CF5FF_Neon", 0.07, { 0.5, 1.35, 0.14 }, { 0.14, 1.22, 0.38 } },
		{ "Bar", "Band_6CF5FF_Neon", 0.07, { -0.5, 1.35, 0.14 }, { -0.14, 1.22, 0.38 } },
		{ "Egg", "Pouch_D45BE8", { 0.44, 0.29, 0.22 }, { 0, 1.2, 0.37 } },
		{ "Egg", "Stone_35D6B4", { 0.3, 0.3, 0.3 }, { 0, 1.24, 0.27 } },
	} },
	-- o taco-cuco: a casinha com o telhado, o mostrador, o cuco para fora e as duas pinhas
	RaraCuco = { Base = "TacoAluminio", Length = 4.603, Center = { 0, 1.401, -0.414 }, Parts = {
		{ "Bar", "Cabo_5C321F", 0.38, { 0, -0.88, 0 }, { 0, 0.6, 0 } },
		{ "Bar", "Cabo_C98240", 0.36, { 0, 0.6, 0 }, { 0, 1.9, 0 } },
		{ "Box", "Casa_C98240", { 1.12, 0.96, 0.66 }, { 0, 2.4, 0 } },
		{ "Box", "Casa_C98240", { 0.78, 0.78, 0.64 }, { 0, 2.86, 0 }, { 0, 0, 45 } },
		{ "Box", "Cabo_7D4527", { 1.36, 0.16, 0.86 }, { 0, 1.9, 0 } },
		{ "Box", "Telha_C23B2E", { 1.24, 0.14, 1.0 }, { 0.42, 3.1, 0 }, { 0, 0, -46 } },
		{ "Box", "Telha_C23B2E", { 1.24, 0.14, 1.0 }, { -0.42, 3.1, 0 }, { 0, 0, 46 } },
		{ "Rod", "Mostrador_FFF1D4", { 0.7, 0.1 }, { 0, 2.34, -0.35 }, { 90, 0, 0 } },
		{ "Egg", "Cuco_FFD42E", { 0.52, 0.56, 0.66 }, { 0, 2.96, -0.86 } },
		{ "Egg", "Cuco_FF8A1F", { 0.18, 0.14, 0.4 }, { 0, 2.96, -1.24 } },
		{ "Egg", "Cuco_2A2233", { 0.13, 0.17, 0.12 }, { 0.12, 3.09, -1.09 } },
		{ "Egg", "Cuco_2A2233", { 0.13, 0.17, 0.12 }, { -0.12, 3.09, -1.09 } },
		{ "Egg", "Pinha_B86F3A", { 0.32, 0.5, 0.32 }, { -0.42, 1.62, -0.14 } },
		{ "Egg", "Pinha_B86F3A", { 0.32, 0.6, 0.32 }, { 0.42, 1.56, -0.14 } },
	} },
	-- a arara de joia: o poleiro, o corpo, o bicão, as asas, o rabo e a coleira
	RaraArara = { Base = "Pistola", Length = 3.623, Center = { 0, 0.523, -0.353 }, Parts = {
		{ "Bar", "Veludo_A81843", 0.48, { 0, 0.55, -0.04 }, { 0, -0.62, 0.25 } },
		{ "Egg", "Pena_1D4FE0", { 0.84, 0.82, 1.7 }, { 0, 0.92, -0.2 } },
		{ "Egg", "Pena_1D4FE0", { 0.76, 0.74, 0.8 }, { 0, 1.06, -1.2 } },
		{ "Egg", "Bico_2C2838", { 0.5, 0.52, 0.86 }, { 0, 0.98, -1.68 }, { -18, 0, 0 } },
		{ "Egg", "Bico_2C2838", { 0.26, 0.62, 0.28 }, { 0, 0.8, -2.0 }, { 14, 0, 0 } },
		{ "Egg", "AsaD_3E8BFF", { 0.18, 0.62, 1.4 }, { 0.42, 0.98, -0.1 }, { 6, 0, 0 } },
		{ "Egg", "AsaE_3E8BFF", { 0.18, 0.62, 1.4 }, { -0.42, 0.98, -0.1 }, { 6, 0, 0 } },
		{ "Egg", "Rabo_3E8BFF", { 0.9, 0.12, 1.2 }, { 0, 1.2, 0.9 }, { -19, 0, 0 } },
		{ "Egg", "Rabo_FFC634", { 0.84, 0.14, 0.4 }, { 0, 1.34, 1.24 }, { -19, 0, 0 } },
		{ "Rod", "Ouro_FFC634", { 0.82, 0.2 }, { 0, 0.94, -0.85 }, { -73, 0, 0 } },
		{ "Egg", "Olho_FFD21F", { 0.1, 0.3, 0.3 }, { 0.35, 1.18, -1.24 } },
		{ "Egg", "Olho_FFD21F", { 0.1, 0.3, 0.3 }, { -0.35, 1.18, -1.24 } },
		{ "Egg", "Olho_2A2233", { 0.1, 0.17, 0.17 }, { 0.38, 1.17, -1.27 } },
		{ "Egg", "Olho_2A2233", { 0.1, 0.17, 0.17 }, { -0.38, 1.17, -1.27 } },
	} },
	-- o porco-cofre: o cabo verde, a pilha de moedas, o porcão de ouro, o focinho e a cartola
	RaraPorco = { Base = "TacoAluminio", Length = 4.638, Center = { 0, 1.419, 0.103 }, Parts = {
		{ "Bar", "Cabo_1F8F57", 0.36, { 0, -0.9, 0 }, { 0, 0.75, 0 } },
		{ "Rod", "Moeda_FFC634", { 0.6, 0.26 }, { 0.02, 0.86, 0 } },
		{ "Rod", "Moeda_E8961E", { 0.56, 0.26 }, { -0.02, 1.12, 0 } },
		{ "Rod", "Moeda_FFC634", { 0.6, 0.4 }, { 0.02, 1.45, 0 } },
		{ "Egg", "Porco_FFC634", { 1.88, 1.57, 1.91 }, { 0, 2.26, 0.06 } },
		{ "Rod", "Focinho_FF9DB0", { 0.66, 0.54 }, { 0, 2.2, -0.95 }, { 90, 0, 0 } },
		{ "Egg", "Olho_2A2233", { 0.23, 0.3, 0.17 }, { 0.37, 2.56, -0.75 } },
		{ "Egg", "Olho_2A2233", { 0.23, 0.3, 0.17 }, { -0.37, 2.56, -0.75 } },
		{ "Egg", "Porco_FFC634", { 0.48, 0.56, 0.2 }, { 0.75, 2.9, -0.36 }, { 0, 0, -38 } },
		{ "Egg", "Porco_FFC634", { 0.48, 0.56, 0.2 }, { -0.75, 2.9, -0.36 }, { 0, 0, 38 } },
		{ "Rod", "Cartola_2B2A3C", { 1.1, 0.08 }, { 0.02, 3.0, -0.33 }, { -13, 0, -9 } },
		{ "Rod", "Cartola_2B2A3C", { 0.7, 0.6 }, { 0.08, 3.3, -0.4 }, { -13, 0, -9 } },
		{ "Rod", "Moeda_E8961E", { 0.56, 0.08 }, { 0.07, 3.16, 0.54 }, { 70, 0, 0 } },
		{ "Egg", "Rabo_E86A86", { 0.22, 0.24, 0.62 }, { 0, 2.46, 1.12 }, { 14, 0, 0 } },
	} },
}

local function roundOff(p: Part)
	local mesh = Instance.new("SpecialMesh") -- a bola do Roblox é sempre redonda; a malha estica
	mesh.MeshType = Enum.MeshType.Sphere
	mesh.Parent = p
end

-- as cores do minério de um degrau, em hexadecimal: o corpo, a clara e a escura
local tones: { [number]: { string } } = {}
local function toneOf(star: number): { string }
	local out = tones[star]
	if not out then
		out = {}
		local ores = (require(script.Parent.LevelBook) :: any).Ores
		for i, c in ores[math.clamp(star, 1, #ores)].Tone do
			out[i] = string.format("%02X%02X%02X", c[1], c[2], c[3])
		end
		tones[star] = out
	end
	return out
end

local function drawLook(model: Model, rows: { any }, tone: { string }?)
	for _, row in rows do
		local form, name = row[1], row[2]
		if tone then
			name = string.gsub(name, "@(%d)", function(n: string): string
				return tone[tonumber(n) :: number]
			end)
		end
		local hex, glow = string.match(name, "_(%x+)_?(%a*)$")
		local color = Color3.fromHex(hex :: string)
		local material = if glow == "Neon" then Enum.Material.Neon else nil
		if form == "Bar" or form == "Pod" then
			local a, b = Vector3.new(table.unpack(row[4])), Vector3.new(table.unpack(row[5]))
			local along = (b - a).Unit
			local side = along:Cross(if math.abs(along.Z) < 0.9 then Vector3.zAxis else Vector3.xAxis).Unit
			local size = Vector3.new((b - a).Magnitude, row[3], row[3])
			local cf = CFrame.fromMatrix((a + b) / 2, along, side)
			if form == "Pod" then
				roundOff(part(model, name, size, cf, color, material))
			else
				part(model, name, size, cf, color, material, Enum.PartType.Cylinder)
			end
		else
			local turn = row[5] or { 0, 0, 0 }
			local cf = CFrame.new(table.unpack(row[4])) * CFrame.Angles(math.rad(turn[1]), math.rad(turn[2]), math.rad(turn[3]))
			if form == "Rod" then
				post(model, name, row[3][2], row[3][1], cf, color, material)
			else
				local p = part(model, name, Vector3.new(table.unpack(row[3])), cf, color, material)
				if form == "Egg" then
					roundOff(p)
				end
			end
		end
	end
end

for id, shape in SHAPES do
	builders[id] = function(model)
		local handle = part(model, "Handle", Vector3.new(table.unpack(shape.Grip)), CFrame.new(), Color3.fromHex("7A4C2A"))
		handle.Transparency = 1
		return handle, Vector3.new(table.unpack(shape.Tip)), CFrame.new(table.unpack(shape.Center))
	end
end

-- o nome do modelo de um degrau, e o maior lado e o centro dele (Shared/ArmShapes, tirado da ficha dos modelos); sem ficha, os da arma de sempre
function WeaponBuilder.Name(id: string, star: number): string
	return "Arma" .. id .. star
end

local function shapeOf(id: string, star: number, center: CFrame): (number, CFrame)
	local row = (require(script.Parent.ArmShapes) :: any)[WeaponBuilder.Name(id, star)]
	if row then
		return row[1], CFrame.new(row[2], row[3], row[4])
	end
	return LENGTH[id] or 2, center
end

-- Sem o modelo do degrau, a arma de sempre se pinta com o minério: que peça vai com a cor do corpo (1), com a clara (2) e com a escura (3). As que não estão aqui (a
-- fita vermelha do taco, o elástico, o bico da pistola) ficam como são: é o que faz a arma continuar sendo ela. Os nomes são os do modelo do Blender e os das peças
local COAT: { [string]: { [string]: number } } = {
	Chinelo = { Sole = 1, Insole = 2, Strap = 3, Handle = 1, StrapL = 3, StrapR = 3 },
	TacoMadeira = { Bat = 1, Knob = 3, Handle = 3, Head = 1, Cap = 1 },
	PeDeCabra = { Bar = 1, Tip = 2, Handle = 1, Hook = 1, Claw = 2, Grip = 3 },
	Estilingue = { Wood = 1, Wrap = 3, Handle = 3, ForkL = 1, ForkR = 1 },
	TacoAluminio = { Bat = 1, Knob = 2, Handle = 3, Head = 1, Cap = 1 },
	Pistola = { Body = 1, Top = 2, Grip = 3, Handle = 3, Barrel = 2 },
}
-- o quanto a pele do degrau espelha: do ouro em diante a arma pega a luz do céu
local SHEEN = { 0, 0, 0.02, 0.1, 0.16, 0.12, 0.12, 0.2 }

local function coat(model: Model, id: string, star: number)
	local map = COAT[id]
	if not map then
		return
	end
	local tone = toneOf(star)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			local n = map[string.match(d.Name, "^%a+") or ""]
			if n then
				d.Color = Color3.fromHex(tone[n])
				d.Reflectance = SHEEN[math.clamp(star, 1, #SHEEN)]
				if d.Material == Enum.Material.Wood and star ~= 1 or d.Material == Enum.Material.Metal and star < 3 then
					d.Material = Enum.Material.SmoothPlastic
				end
			end
		end
	end
end

--[[ Monta a arma. Devolve (model, handle, muzzleAttachment).
	O Handle fica na origem; a ponta (Muzzle) marca de onde sai o rastro.
	star = o degrau (1 a 8); nil = a arma de sempre, sem minério (a cena de uma arma rara).
	look = o nome do visual raro (RaraPastel...), ou nil: a arma de sempre. O Handle e o Muzzle são os da arma base; um visual que não é desta
	arma (ou que não existe) não muda nada. ]]
function WeaponBuilder.Weapon(id: string, look: string?, star: number?): (Model, BasePart, Attachment)
	local build = builders[id] or builders.Pistola
	local model = Instance.new("Model")
	model.Name = id
	local handle, tip, center = build(model)

	local muzzle = Instance.new("Attachment")
	muzzle.Name = "Muzzle"
	muzzle.Position = handle.CFrame:PointToObjectSpace(tip)
	muzzle.Parent = handle

	local rare = if look then LOOKS[look] else nil
	if look and rare and rare.Base == id then
		for _, d in model:GetChildren() do
			if d ~= handle then
				d:Destroy()
			end
		end
		handle.Transparency = 1
		if not try3D(look, model, rare.Length, CFrame.new(table.unpack(rare.Center))) then
			local shape = Instance.new("Model")
			shape.Name = "Model3D" -- o mesmo nome do modelo: é ele que o WeaponFX copia quando a arma voa (o chinelo)
			drawLook(shape, rare.Parts)
			shape.Parent = model
		end
	elseif star and try3D(WeaponBuilder.Name(id, star), model, shapeOf(id, star, center)) then
		handle.Transparency = 1
	elseif try3D(id, model, LENGTH[id] or 2, center) then
		handle.Transparency = 1
		if star then
			coat(model, id, star)
		end
	elseif SHAPES[id] then
		local body = Instance.new("Model")
		body.Name = "Model3D"
		drawLook(body, SHAPES[id].Parts, toneOf(star or 1))
		body.Parent = model
	elseif star then
		coat(model, id, star)
	end
	weldAll(model, handle)
	model.PrimaryPart = handle
	return model, handle, muzzle
end

return WeaponBuilder
