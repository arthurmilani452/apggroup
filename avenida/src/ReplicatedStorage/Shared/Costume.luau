--[[
	Costume (ModuleScript em ReplicatedStorage > Shared)
	As fantasias da loja de Robux (Config.Store.Items, Type "Outfit") por cima do boneco da pessoa: VOVÓ DO CRIME, NINJA DA LAJE e VIRA-LATA
	CARAMELO; e o prêmio da Praça do mês (Kind "Prize"), a MÁSCARA DE PENAS. Cada peça vai soldada num membro do R15 e cresce com ele. As costas
	ficam livres: ali vai o malote.
	A peça é o modelo do Blender (Models3D.<nome>, avenida/art/blender/Fantasias.py e, a máscara, PracaMes.py: a Pivot no centro do membro);
	enquanto o modelo não existe, são as formas simples do SHAPES, nas mesmas medidas e cores.
	  Costume.Wear(character, id?, trying?) -> veste (e tira a que estava); nil = só tira. O servidor veste para todos; com `trying`, é a prova
	                                 numa tela só: entra por cima da de verdade, que some enquanto isso e volta sozinha
	  Costume.Of(character)        -> a fantasia que ele está usando, ou nil
	Quem usa fantasia fica sem o chapéu e o cabelo do boneco, que voltam quando ela sai (a máscara vai só no rosto: eles ficam, Costume.Light).
	Nenhuma peça colide, pesa ou entra em consulta.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Costume = {}

local FOLDER, TRYING = "Fantasia", "FantasiaProva"
local HID = "FantasiaEscondeu" -- a transparência de antes, no que a fantasia escondeu

-- o tamanho de cada membro em que as peças foram desenhadas (o "attach" do models.json)
local REF: { [string]: Vector3 } = {
	Head = Vector3.new(1.2, 1.2, 1.2),
	UpperTorso = Vector3.new(2, 1.6, 1),
	LowerTorso = Vector3.new(2, 0.4, 1),
	Limb = Vector3.new(1, 0.3, 1),
}
-- o boneco antigo (R6): o membro que faz o papel, e quanto o centro da peça sobe nele
local R6: { [string]: { any } } = {
	UpperTorso = { "Torso", 0.2, Vector3.new(2, 2, 1) },
	LowerTorso = { "Torso", -0.8, Vector3.new(2, 2, 1) },
	LeftHand = { "Left Arm", -0.85, Vector3.new(1, 2, 1) },
	RightHand = { "Right Arm", -0.85, Vector3.new(1, 2, 1) },
	LeftFoot = { "Left Leg", -0.85, Vector3.new(1, 2, 1) },
	RightFoot = { "Right Leg", -0.85, Vector3.new(1, 2, 1) },
}

-- membro -> peça
Costume.Pieces = {
	Vovo = { Head = "VovoCabelo", UpperTorso = "VovoXale", LowerTorso = "VovoSaia", LeftFoot = "VovoPantufa", RightFoot = "VovoPantufa" },
	Ninja = { Head = "NinjaCamiseta", LowerTorso = "NinjaCinto", LeftFoot = "NinjaChinelo", RightFoot = "NinjaChinelo" },
	Caramelo = {
		Head = "CarameloCapuz", UpperTorso = "CarameloColeira", LowerTorso = "CarameloRabo", LeftFoot = "CarameloPata", RightFoot = "CarameloPata",
		LeftHand = "CarameloPata", RightHand = "CarameloPata",
	},
	Penas = { Head = "MascaraPenas" },
} :: { [string]: { [string]: string } }
Costume.Light = { Penas = true } :: { [string]: boolean } -- cobre só o rosto: o cabelo e o chapéu da pessoa ficam

-- a reserva: { forma, cor, tamanho x y z, lugar x y z, giro x y z }. "O" bola (ou ovo), "C" cilindro em pé (o eixo no y), "B" bloco
local SHAPES: { [string]: { { any } } } = {
	VovoCabelo = {
		{ "O", "#D6CEE8", 1.48, 1.45, 1.36, 0, 0.16, 0.16 },
		{ "O", "#D6CEE8", 0.46, 0.46, 0.46, -0.5, 0.42, -0.4 },
		{ "O", "#D6CEE8", 0.46, 0.46, 0.46, 0.5, 0.42, -0.4 },
		{ "O", "#D6CEE8", 0.8, 0.68, 0.76, 0, 0.96, 0.34 },
		{ "C", "#F04A8C", 0.3, 0.32, 0.3, -0.3, 0.62, -0.42, 0, 0, 90 },
		{ "C", "#5CD6B2", 0.3, 0.32, 0.3, 0, 0.68, -0.46, 0, 0, 90 },
		{ "C", "#F04A8C", 0.3, 0.32, 0.3, 0.3, 0.62, -0.42, 0, 0, 90 },
		{ "C", "#D69858", 0.07, 1.4, 0.07, 0, 1, 0.34, 0, 0, 62 },
		{ "C", "#D69858", 0.07, 1.4, 0.07, 0, 1, 0.34, 0, 0, -62 },
		{ "C", "#FFC83D", 0.5, 0.05, 0.5, -0.27, 0.06, -0.66, 90, 0, 0 },
		{ "C", "#FFC83D", 0.5, 0.05, 0.5, 0.27, 0.06, -0.66, 90, 0, 0 },
		{ "C", "#D8F0FF", 0.4, 0.07, 0.4, -0.27, 0.06, -0.66, 90, 0, 0 },
		{ "C", "#D8F0FF", 0.4, 0.07, 0.4, 0.27, 0.06, -0.66, 90, 0, 0 },
	},
	VovoXale = {
		{ "O", "#BE3868", 2.4, 1.5, 1.36, 0, 0.28, 0 },
		{ "B", "#BE3868", 0.95, 0.95, 0.1, 0, -0.02, -0.6, 0, 0, 45 },
		{ "O", "#FFC83D", 0.26, 0.26, 0.14, 0, 0.2, -0.68 },
		{ "O", "#FFFAF0", 0.18, 0.18, 0.18, 0, 0.62, -0.68 },
		{ "O", "#FFFAF0", 0.18, 0.18, 0.18, -0.28, 0.65, -0.62 },
		{ "O", "#FFFAF0", 0.18, 0.18, 0.18, 0.28, 0.65, -0.62 },
	},
	VovoSaia = {
		{ "O", "#5CD6B2", 2.5, 2, 1.8, 0, -0.45, 0 },
		{ "C", "#FFFAF0", 2.5, 0.14, 1.8, 0, -1.1, 0 },
		{ "B", "#FFF0D6", 1.2, 1.1, 0.1, 0, -0.46, -0.92, -8, 0, 0 },
		{ "B", "#FF8CBA", 0.56, 0.4, 0.1, 0.16, -0.5, -1, -8, 0, 0 },
		{ "O", "#F04A8C", 0.3, 0.3, 0.14, -0.9, -0.6, -0.68 },
		{ "O", "#F04A8C", 0.3, 0.3, 0.14, 0.9, -0.6, -0.68 },
	},
	VovoPantufa = {
		{ "O", "#FF8CBA", 1.25, 0.66, 1.56, 0, 0, -0.12 },
		{ "O", "#FFFAF0", 1.28, 0.26, 1.58, 0, -0.13, -0.12 },
		{ "O", "#FF8CBA", 0.2, 0.54, 0.2, -0.2, 0.42, -0.46, 28, 0, 16 },
		{ "O", "#FF8CBA", 0.2, 0.54, 0.2, 0.2, 0.42, -0.46, 28, 0, -16 },
		{ "O", "#1C1A24", 0.12, 0.12, 0.12, -0.19, 0.14, -0.77 },
		{ "O", "#1C1A24", 0.12, 0.12, 0.12, 0.19, 0.14, -0.77 },
	},
	NinjaCamiseta = {
		{ "C", "#FFD628", 1.42, 0.5, 1.42, 0, 0.56, 0 },
		{ "C", "#FFD628", 1.42, 0.52, 1.42, 0, -0.38, 0 },
		{ "B", "#FFD628", 1.3, 0.56, 0.7, 0, 0.1, 0.35 },
		{ "C", "#1A9654", 1.44, 0.09, 1.44, 0, 0.3, 0 },
		{ "C", "#1A9654", 1.44, 0.09, 1.44, 0, -0.14, 0 },
		{ "O", "#FFD628", 0.42, 0.38, 0.38, 0, 0.2, 0.8 },
		{ "O", "#FFD628", 0.7, 0.4, 0.4, -0.45, 0.26, 0.95, 0, 0, -20 },
		{ "O", "#FFD628", 0.7, 0.4, 0.4, 0.45, 0.26, 0.95, 0, 0, 20 },
	},
	NinjaCinto = {
		{ "B", "#EAD8B2", 2.14, 0.32, 1.16, 0, 0, 0 },
		{ "O", "#EAD8B2", 0.36, 0.3, 0.28, -0.32, 0, -0.66 },
		{ "B", "#E83A3A", 0.16, 0.44, 0.12, 0.14, -0.14, -0.72 },
		{ "B", "#2E7AEC", 0.16, 0.44, 0.12, 0.46, -0.14, -0.72 },
		{ "B", "#1A9654", 0.16, 0.44, 0.12, 0.78, -0.14, -0.7 },
		{ "B", "#F04A8C", 0.16, 0.44, 0.12, -0.78, -0.14, -0.7 },
		{ "C", "#E83A3A", 0.17, 2.8, 0.17, -0.42, -0.02, 0.76, 0, 0, 80 },
		{ "B", "#2E7AEC", 0.3, 0.92, 0.36, 1.02, -0.27, 0.76, 0, 0, -10 },
		{ "B", "#ECB454", 0.56, 0.86, 0.26, 1.42, -0.34, 0.76, 0, 0, -10 },
	},
	NinjaChinelo = {
		{ "O", "#2E7AEC", 1.04, 0.24, 1.6, 0, -0.24, -0.06 },
		{ "B", "#2E7AEC", 0.14, 0.12, 0.66, -0.3, 0.17, -0.36, -20, -42, 0 },
		{ "B", "#2E7AEC", 0.14, 0.12, 0.66, 0.3, 0.17, -0.36, -20, 42, 0 },
	},
	CarameloCapuz = {
		{ "C", "#E29646", 1.54, 0.36, 1.54, 0, 0.6, 0 },
		{ "O", "#E29646", 1.5, 0.76, 1.5, 0, 0.66, 0 },
		{ "B", "#E29646", 1.34, 1.2, 0.74, 0, 0, 0.36 },
		{ "B", "#E29646", 0.18, 1.2, 0.9, -0.68, 0, 0 },
		{ "B", "#E29646", 0.18, 1.2, 0.9, 0.68, 0, 0 },
		{ "O", "#FFE2B2", 0.8, 0.52, 0.76, 0, 0.6, -0.86 },
		{ "O", "#1C1A24", 0.34, 0.24, 0.22, 0, 0.75, -1.2 },
		{ "O", "#FF7486", 0.2, 0.4, 0.12, 0.2, 0.26, -1.16 },
		{ "O", "#1C1A24", 0.24, 0.28, 0.16, -0.29, 0.88, -0.68 },
		{ "O", "#1C1A24", 0.24, 0.28, 0.16, 0.29, 0.88, -0.68 },
		{ "O", "#B2662A", 0.36, 0.86, 0.3, -0.62, 1.1, 0.04, 0, 0, 12 },
		{ "O", "#B2662A", 0.36, 0.8, 0.3, 0.92, 0.78, -0.04, 0, 0, 24 },
	},
	CarameloColeira = {
		{ "C", "#E83A3A", 1.46, 0.22, 1.26, 0, 0.82, 0 },
		{ "B", "#FFC83D", 0.4, 0.14, 0.1, 0, 0.5, -0.66 },
		{ "O", "#FFE2B2", 1.36, 1.3, 0.24, 0, -0.2, -0.5 },
	},
	CarameloRabo = {
		{ "O", "#E29646", 0.4, 0.36, 1.1, 0.08, -0.08, 0.92, 0, 10, 0 },
		{ "O", "#E29646", 0.44, 1, 0.44, 0.62, 0.3, 1.44, 0, 0, -30 },
		{ "O", "#FFE2B2", 0.36, 0.42, 0.36, 0.86, 0.86, 1.2 },
	},
	CarameloPata = {
		{ "O", "#E29646", 1.3, 0.74, 1.4, 0, 0.02, -0.02 },
		{ "O", "#FFE2B2", 0.4, 0.37, 0.44, -0.36, -0.06, -0.56 },
		{ "O", "#FFE2B2", 0.4, 0.37, 0.44, 0, -0.06, -0.68 },
		{ "O", "#FFE2B2", 0.4, 0.37, 0.44, 0.36, -0.06, -0.56 },
	},
	MascaraPenas = {
		{ "O", "#23252F", 1.34, 0.5, 0.34, 0, 0.12, -0.54 },
		{ "O", "#FFFFFF", 0.34, 0.3, 0.12, -0.28, 0.13, -0.7 },
		{ "O", "#FFFFFF", 0.34, 0.3, 0.12, 0.28, 0.13, -0.7 },
		{ "O", "#23252F", 0.13, 0.15, 0.08, -0.24, 0.12, -0.76 },
		{ "O", "#23252F", 0.13, 0.15, 0.08, 0.24, 0.12, -0.76 },
		{ "O", "#FFC83D", 0.24, 0.24, 0.14, 0, 0.42, -0.68 },
		{ "O", "#F23D7F", 0.34, 1, 0.14, -0.75, 0.61, -0.5, 0, 0, 66 },
		{ "O", "#FFC83D", 0.34, 1, 0.14, -0.57, 0.87, -0.5, 0, 0, 44 },
		{ "O", "#2EC4D6", 0.34, 1, 0.14, -0.34, 1.11, -0.5, 0, 0, 22 },
		{ "O", "#8A5BE0", 0.34, 1.1, 0.14, 0.0, 1.18, -0.5, 0, 0, 0 },
		{ "O", "#2EC4D6", 0.34, 1, 0.14, 0.34, 1.11, -0.5, 0, 0, -22 },
		{ "O", "#FFC83D", 0.34, 1, 0.14, 0.57, 0.87, -0.5, 0, 0, -44 },
		{ "O", "#F23D7F", 0.34, 1, 0.14, 0.75, 0.61, -0.5, 0, 0, -66 },
	},
}
Costume.Shapes = SHAPES

local UPRIGHT = CFrame.Angles(0, 0, math.rad(90)) -- o cilindro do Roblox nasce deitado no eixo X

local function plain(part: BasePart)
	part.Anchored = false
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	part.Massless = true
	part.CastShadow = false
end

-- a peça `part`, no frame da peça desenhada: soldada no membro, do tamanho dele
local function attach(parent: Instance, limb: BasePart, part: BasePart, at: CFrame, k: Vector3)
	plain(part)
	local offset = CFrame.new(at.Position * k) * at.Rotation
	part.Size = Vector3.new(
		part.Size.X * (at.RightVector * k).Magnitude,
		part.Size.Y * (at.UpVector * k).Magnitude,
		part.Size.Z * (at.LookVector * k).Magnitude
	)
	part.CFrame = limb.CFrame * offset
	local weld = Instance.new("Weld")
	weld.Part0 = limb
	weld.Part1 = part
	weld.C0 = offset
	weld.Parent = part
	part.Parent = parent
end

local function fromModel(parent: Instance, limb: BasePart, template: Instance, base: CFrame, k: Vector3): boolean
	local pivot = template:FindFirstChild("Pivot", true)
	if not (pivot and pivot:IsA("BasePart")) then
		return false
	end
	for _, d in template:GetDescendants() do
		if d:IsA("BasePart") and d ~= pivot then
			local part = d:Clone()
			part:ClearAllChildren()
			attach(parent, limb, part, base * pivot.CFrame:ToObjectSpace(d.CFrame), k)
		end
	end
	return true
end

local function fromShapes(parent: Instance, limb: BasePart, name: string, base: CFrame, k: Vector3)
	for _, row in SHAPES[name] do
		local part = Instance.new("Part")
		part.Name = name
		part.Color = Color3.fromHex(row[2])
		part.Material = Enum.Material.SmoothPlastic
		part.TopSurface = Enum.SurfaceType.Smooth
		part.BottomSurface = Enum.SurfaceType.Smooth
		local at = base * CFrame.new(row[6], row[7], row[8]) * CFrame.Angles(math.rad(row[9] or 0), math.rad(row[10] or 0), math.rad(row[11] or 0))
		local size = Vector3.new(row[3], row[4], row[5])
		if row[1] == "O" then
			local mesh = Instance.new("SpecialMesh") -- a bola do Roblox é sempre redonda; a malha estica
			mesh.MeshType = Enum.MeshType.Sphere
			mesh.Parent = part
		elseif row[1] == "C" then
			part.Shape = Enum.PartType.Cylinder
			at, size = at * UPRIGHT, Vector3.new(size.Y, size.X, size.Z)
		end
		part.Size = size
		attach(parent, limb, part, at, k)
	end
end

-- o chapéu e o cabelo do boneco (não o que a pessoa tem nas mãos ou no rosto)
local function hair(character: Model, hide: boolean)
	for _, d in character:GetChildren() do
		if d:IsA("Accessory") and (d.AccessoryType == Enum.AccessoryType.Hair or d.AccessoryType == Enum.AccessoryType.Hat) then
			for _, part in d:GetDescendants() do
				if part:IsA("BasePart") then
					local before = part:GetAttribute(HID)
					if hide and before == nil then
						part:SetAttribute(HID, part.Transparency)
						part.Transparency = 1
					elseif not hide and type(before) == "number" then
						part.Transparency = before
						part:SetAttribute(HID, nil)
					end
				end
			end
		end
	end
end

function Costume.Of(character: Model): string?
	local folder = character:FindFirstChild(FOLDER)
	return if folder then folder:GetAttribute("Id") else nil
end

function Costume.Wear(character: Model, id: string?, trying: boolean?)
	local name = if trying then TRYING else FOLDER
	local old = character:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	local pieces = if id then Costume.Pieces[id] else nil
	local real = if trying then character:FindFirstChild(FOLDER) else nil
	if real then
		for _, part in real:GetChildren() do
			if part:IsA("BasePart") then
				part.LocalTransparencyModifier = if pieces then 1 else 0
			end
		end
	end
	local worn = if real then real:GetAttribute("Id") else nil
	hair(character, (pieces ~= nil and not Costume.Light[id :: string]) or (real ~= nil and not Costume.Light[worn :: any]))
	if not pieces then
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = name
	folder:SetAttribute("Id", id)
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	for member, piece in pieces do
		local ref = REF[member] or REF.Limb
		local limb = character:FindFirstChild(member)
		local base = CFrame.identity
		if not limb and R6[member] then
			local as = R6[member]
			limb = character:FindFirstChild(as[1])
			base, ref = CFrame.new(0, as[2], 0), as[3]
		end
		if limb and limb:IsA("BasePart") then
			local k = limb.Size / ref
			if ref == REF.Limb then
				k = Vector3.one * k.X -- mão e pé: a peça inteira do tamanho deles, sem achatar
			elseif member == "Head" and limb.Size.X > limb.Size.Y * 1.5 then
				k = Vector3.one -- a cabeça do boneco antigo é uma peça de 2 x 1 com a malha redonda por cima
			end
			local template = models and models:FindFirstChild(piece)
			if not (template and fromModel(folder, limb, template, base, k)) then
				fromShapes(folder, limb, piece, base, k)
			end
		end
	end
	folder.Parent = character
end

return Costume
