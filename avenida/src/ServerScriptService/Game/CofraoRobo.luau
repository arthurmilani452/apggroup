--[[
	CofraoRobo: o corpo dos dois robôs do Banco Cofrão, o caixa eletrônico que ganhou pernas (Config.GuardLook.Kinds.RoboCofrao, Outfit "Robot").
	O GuardBody monta o R15 de sempre, que é quem anda, bate e cai, e chama daqui: os membros e a cabeça somem e cada um veste a peça dele do
	Blender (Config.Cofrao.Robots.Wear, CofraoRobo* no ServerStorage.Models3D: só o robô já vestido vai para as telas). A peça que não chegou é
	feita aqui, no mesmo jeito: corpo azul de canto redondo, monocelha franzida, boca cheia de nota, braço de mola, luva de lavar louça e meia
	com chinelo.
	A cara é a tela: três imagens (Config.Cofrao.Robots.Faces no Shared/AssetIds), uma por humor; sem elas, três caras desenhadas com quadros.
	O humor segue o que o Guards já escreve no modelo: Knocked = "cartão recusado", Chasing = bravo, o resto = de plantão. O servidor só
	liga e desliga as três, então quem entra depois vê a certa.
	  CofraoRobo.Dress(model, folder, look, tools)   tools = { Piece, Egg, Gear }, do GuardBody
	  CofraoRobo.Mood(model): string                 "Calm" | "Angry" | "Denied"
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local AssetIds: any = require(ReplicatedStorage.Shared.AssetIds)
local Config = require(ReplicatedStorage.Shared.Config)

local CofraoRobo = {}

local R = Config.Cofrao.Robots
local TORSO = Vector3.new(2, 1.6, 1) -- o tronco em que tudo do corpo foi medido
local CYAN, EMBER, RED = Color3.fromRGB(112, 236, 255), Color3.fromRGB(255, 150, 52), Color3.fromRGB(255, 56, 70)
local INK, PALE, GOLD, PINK = Color3.fromRGB(38, 28, 60), Color3.fromRGB(196, 246, 190), Color3.fromRGB(255, 196, 64), Color3.fromRGB(255, 120, 170)
local CYL, NEON, METAL = Enum.PartType.Cylinder, Enum.Material.Neon, Enum.Material.Metal
local UP = CFrame.Angles(0, 0, math.rad(90)) -- o cilindro em pé
local FACING = CFrame.Angles(0, math.rad(90), 0) -- o cilindro deitado, de cara para a frente

type Tools = { Piece: any, Egg: any, Gear: any }

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

function CofraoRobo.Mood(model: Instance): string
	if model:GetAttribute("Knocked") == true then
		return "Denied"
	end
	return if model:GetAttribute("Chasing") == true then "Angry" else "Calm"
end

---------------------------------------------------------------------
-- A cara
---------------------------------------------------------------------

local function box(parent: Instance, name: string, x: number, y: number, w: number, h: number, color: Color3, round: number, turn: number?): Frame
	local f = Instance.new("Frame")
	f.Name = name
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.Position, f.Size = UDim2.fromScale(x, y), UDim2.fromScale(w, h)
	f.BackgroundColor3, f.BorderSizePixel = color, 0
	f.Rotation = turn or 0
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(round, 0)
	corner.Parent = f
	f.Parent = parent
	return f
end

-- as caras de quadros, para enquanto a imagem não chegou
local DRAW: { [string]: (face: Frame, dark: Color3) -> () } = {
	-- de plantão: a pálpebra caída e a bochecha rosada
	Calm = function(face, dark)
		for _, s in { -1, 1 } do
			local x = 0.5 + 0.17 * s
			box(face, "Eye", x, 0.52, 0.22, 0.42, CYAN, 0.35)
			box(face, "Pupil", x - 0.02, 0.56, 0.1, 0.17, dark, 1)
			box(face, "Lid", x, 0.33, 0.26, 0.2, dark, 0, 5 * s)
			box(face, "Cheek", 0.5 + 0.33 * s, 0.76, 0.11, 0.09, PINK, 1)
		end
	end,
	-- viu ladrão: os olhos em brasa, franzidos
	Angry = function(face, dark)
		for _, s in { -1, 1 } do
			local x = 0.5 + 0.2 * s
			box(face, "Eye", x, 0.56, 0.27, 0.46, EMBER, 0.3)
			box(face, "Pupil", x - 0.05 * s, 0.6, 0.09, 0.15, dark, 1)
			box(face, "Lid", x - 0.02 * s, 0.33, 0.4, 0.24, dark, 0, -20 * s)
		end
	end,
	-- cartão recusado
	Denied = function(face)
		for _, s in { -1, 1 } do
			box(face, "Bar", 0.5, 0.5, 0.52, 0.15, RED, 1, 45 * s)
		end
	end,
}

local function screen(model: Model, folder: Instance, torso: BasePart, look: any, tools: Tools)
	local S = R.Screen
	local k = torso.Size / TORSO
	local plate = tools.Piece(folder, torso, "Screen", Vector3.new(S.Size[1] * k.X, S.Size[2] * k.Y, 0.05),
		CFrame.new(S.At[1] * k.X, S.At[2] * k.Y, S.At[3] * k.Z) * CFrame.Angles(math.rad(S.Tilt), 0, 0), rgb(look.Screen))
	plate.Transparency, plate.CastShadow = 1, false
	local gui = Instance.new("SurfaceGui")
	gui.Name = "Face"
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = S.PixelsPerStud
	gui.MaxDistance = S.Distance
	gui.LightInfluence = 0
	local faces: { [string]: GuiObject } = {}
	for mood, icon in R.Faces do
		local id = AssetIds[icon]
		if id and id ~= "" then -- (vazio: a imagem ainda não foi enviada)
			local image = Instance.new("ImageLabel")
			image.Image, image.BackgroundTransparency = id, 1
			image.Size = UDim2.fromScale(1, 1)
			image.Name, image.Parent = mood, gui
			faces[mood] = image
		else
			local face = box(gui, mood, 0.5, 0.5, 1, 1, rgb(look.Screen), 0.2)
			face.ClipsDescendants = true
			DRAW[mood](face, rgb(look.Screen))
			faces[mood] = face
		end
	end
	gui.Parent = plate
	local function refresh()
		local now = CofraoRobo.Mood(model)
		for mood, face in faces do
			face.Visible = mood == now
		end
	end
	refresh()
	model:GetAttributeChangedSignal("Knocked"):Connect(refresh)
	model:GetAttributeChangedSignal("Chasing"):Connect(refresh)
end

---------------------------------------------------------------------
-- As peças feitas aqui (membro -> o que ele veste, no tamanho do R15 padrão)
---------------------------------------------------------------------

type Maker = (name: string, size: Vector3, at: CFrame, color: Color3, shape: Enum.PartType?, material: Enum.Material?) -> Part
type Kit = { Part: Maker, Egg: (name: string, size: Vector3, at: CFrame, color: Color3) -> Part, Look: any, Side: number }

-- um bloco de quinas redondas: duas caixas cruzadas e um cilindro em cada quina. flat = de cara para a frente (uma placa), senão em pé
local function rounded(kit: Kit, name: string, w: number, h: number, d: number, r: number, at: CFrame, color: Color3, flat: boolean?)
	local a, b = if flat then h else d, if flat then d else h -- a = o outro lado redondo, b = o comprido
	local function size(x: number, y: number): Vector3
		return if flat then Vector3.new(x, y, b) else Vector3.new(x, b, y)
	end
	kit.Part(name, size(w - 2 * r, a), at, color)
	kit.Part(name, size(w, a - 2 * r), at, color)
	for _, s in { -1, 1 } do
		for _, t in { -1, 1 } do
			local u, v = s * (w / 2 - r), t * (a / 2 - r)
			local spot = if flat then CFrame.new(u, v, 0) * FACING else CFrame.new(u, 0, v) * UP
			kit.Part(name, Vector3.new(b, 2 * r, 2 * r), at * spot, color, CYL)
		end
	end
end

local MAKE: { [string]: (kit: Kit) -> () } = {
	UpperTorso = function(kit)
		local L = kit.Look
		local blue, navy, cream, bill = rgb(L.Shirt), rgb(L.Hat), rgb(L.Panel), rgb(L.Bill)
		rounded(kit, "Body", 2.9, 3.1, 1.8, 0.45, CFrame.new(0, 0.7, -0.08), blue)
		kit.Egg("BodyTop", Vector3.new(2.8, 0.6, 1.74), CFrame.new(0, 2.24, -0.08), blue)
		local front = CFrame.new(0, 0.62, -0.96) * CFrame.Angles(math.rad(R.Screen.Tilt), 0, 0)
		rounded(kit, "Front", 2.4, 2.8, 0.12, 0.4, front, cream, true)
		rounded(kit, "Frame", 2.2, 1.4, 0.16, 0.32, front * CFrame.new(0, 0.78, -0.06), navy, true)
		-- a boca: cinco notas de dente e uma de língua
		kit.Egg("Mouth", Vector3.new(1.9, 0.86, 0.2), front * CFrame.new(0, -0.42, -0.05), INK)
		for i = -2, 2 do
			kit.Part("Tooth", Vector3.new(0.26, 0.32 - 0.03 * math.abs(i), 0.06), front * CFrame.new(i * 0.33, -0.2 + 0.02 * i * i, -0.16) * CFrame.Angles(math.rad(-12), 0, math.rad(4 * i)), bill)
		end
		local tongue = front * CFrame.new(0.24, -0.72, -0.28) * CFrame.Angles(math.rad(-34), 0, math.rad(6))
		kit.Part("Tongue", Vector3.new(0.52, 0.72, 0.06), tongue, bill)
		kit.Part("TongueMark", Vector3.new(0.26, 0.38, 0.08), tongue, PALE)
		for i, color in { bill, GOLD, RED } do
			kit.Egg("Button", Vector3.new(0.34, 0.34, 0.24), front * CFrame.new((i - 2) * 0.62, -1.17, -0.07), color)
		end
		for _, s in { -1, 1 } do
			local brow = CFrame.new(0.72 * s, 2.3, -0.96) * CFrame.Angles(0, 0, math.rad(16 * s))
			kit.Egg("Brow", Vector3.new(1.86, 0.54, 0.54), brow, navy)
			kit.Part("Shoulder", Vector3.new(0.2, 1, 1), CFrame.new(1.47 * s, 0.62, -0.04), rgb(L.Steel), CYL, METAL)
		end
		kit.Part("SirenBase", Vector3.new(0.2, 0.92, 0.92), CFrame.new(0, 2.56, -0.08) * UP, navy, CYL)
		kit.Egg("Siren", Vector3.new(0.66, 0.9, 0.66), CFrame.new(0, 2.72, -0.08), RED).Material = NEON
		-- atrás: a portinha de quem conserta
		rounded(kit, "Hatch", 1.8, 1.8, 0.1, 0.35, CFrame.new(0, 0.95, 0.85), cream, true)
		kit.Part("HatchWheel", Vector3.new(0.14, 0.96, 0.96), CFrame.new(0, 0.95, 0.93) * FACING, GOLD, CYL, METAL)
		kit.Part("HatchHub", Vector3.new(0.16, 0.6, 0.6), CFrame.new(0, 0.95, 0.94) * FACING, cream, CYL)
	end,
	LowerTorso = function(kit)
		kit.Egg("Hip", Vector3.new(2.5, 0.8, 1.6), CFrame.new(0, -0.16, 0), rgb(kit.Look.Pants))
		rounded(kit, "Belt", 2.74, 0.24, 1.78, 0.42, CFrame.new(0, -0.08, 0), GOLD)
	end,
	UpperArm = function(kit)
		local at = CFrame.new(0.42 * kit.Side, 0, 0)
		kit.Part("ArmCore", Vector3.new(1.3, 0.4, 0.4), at * UP, rgb(kit.Look.Pants), CYL)
		for i = -1, 1 do
			kit.Part("Spring", Vector3.new(0.17, 0.8, 0.8), at * CFrame.new(0, i * 0.4, 0) * CFrame.Angles(0, 0, math.rad(82)), rgb(kit.Look.Steel), CYL, METAL)
		end
	end,
	Hand = function(kit)
		local at, yellow = CFrame.new(0.42 * kit.Side, 0, 0), rgb(kit.Look.Gloves)
		kit.Part("GloveCuff", Vector3.new(0.36, 1.04, 1.04), at * CFrame.new(0, 0.26, 0) * UP, yellow, CYL)
		kit.Egg("Glove", Vector3.new(0.74, 0.96, 1), at * CFrame.new(0, -0.28, 0), yellow)
		kit.Egg("Thumb", Vector3.new(0.36, 0.6, 0.36), at * CFrame.new(0, -0.14, -0.5) * CFrame.Angles(math.rad(-34), 0, 0), yellow)
	end,
	UpperLeg = function(kit)
		kit.Egg("Leg", Vector3.new(0.94, 1.6, 0.94), CFrame.new(0.24 * kit.Side, 0, 0), rgb(kit.Look.Pants))
	end,
	LowerLeg = function(kit)
		local at = CFrame.new(0.24 * kit.Side, 0, 0)
		kit.Egg("Leg", Vector3.new(0.88, 1.2, 0.88), at * CFrame.new(0, 0.2, 0), rgb(kit.Look.Pants))
		kit.Part("Sock", Vector3.new(0.7, 1.04, 1.04), at * CFrame.new(0, -0.24, 0) * UP, rgb(kit.Look.Sock), CYL)
		kit.Part("SockStripe", Vector3.new(0.13, 1.08, 1.08), at * CFrame.new(0, -0.06, 0) * UP, rgb(kit.Look.Slipper), CYL)
		kit.Part("SockStripe", Vector3.new(0.13, 1.08, 1.08), at * CFrame.new(0, -0.3, 0) * UP, RED, CYL)
	end,
	Foot = function(kit)
		local at = CFrame.new(0.24 * kit.Side, 0, 0) * CFrame.Angles(0, math.rad(-10 * kit.Side), 0)
		kit.Egg("Sock", Vector3.new(1.04, 0.86, 1.7), at * CFrame.new(0, 0.1, -0.3), rgb(kit.Look.Sock))
		kit.Part("Slipper", Vector3.new(0.18, 1.3, 1.3), at * CFrame.new(0, -0.08, -0.76) * UP, rgb(kit.Look.Slipper), CYL)
		kit.Part("Slipper", Vector3.new(0.18, 1.2, 1.2), at * CFrame.new(0, -0.08, 0.2) * UP, rgb(kit.Look.Slipper), CYL)
		kit.Part("Slipper", Vector3.new(1.24, 0.18, 0.96), at * CFrame.new(0, -0.08, -0.28), rgb(kit.Look.Slipper))
		for _, s in { -1, 1 } do
			kit.Part("Strap", Vector3.new(0.18, 0.1, 0.92), at * CFrame.new(0.26 * s, 0.42, -0.66) * CFrame.Angles(math.rad(-24), math.rad(30 * s), 0), rgb(kit.Look.Gloves))
		end
	end,
}
MAKE.LowerArm = MAKE.UpperArm

---------------------------------------------------------------------
-- Vestir
---------------------------------------------------------------------

local function make(folder: Instance, limb: BasePart, row: any, side: number, look: any, tools: Tools)
	local build = MAKE[row.Part]
	if not build then
		return
	end
	-- o membro de verdade / o do desenho: a peça acompanha o tamanho do corpo
	local k = limb.Size / Vector3.new(row.Size[1], row.Size[2], row.Size[3])
	local function place(at: CFrame): CFrame
		return CFrame.new(at.Position * k) * at.Rotation
	end
	build({
		Look = look, Side = side,
		Part = function(name, size, at, color, shape, material)
			return tools.Piece(folder, limb, name, size, place(at), color, shape, material)
		end,
		Egg = function(name, size, at, color)
			return tools.Egg(folder, limb, name, size, place(at), color)
		end,
	})
end

-- a peça do Blender: a do servidor ou, importada à mão no Studio, a de todos
local function blender(name: string): Instance?
	for _, place in { ServerStorage, ReplicatedStorage } :: { Instance } do
		local models = place:FindFirstChild("Models3D")
		local found = models and models:FindFirstChild(name)
		if found then
			return found
		end
	end
	return nil
end

function CofraoRobo.Dress(model: Model, folder: Instance, look: any, tools: Tools)
	for _, row in R.Wear do
		local template = blender(row.Model)
		for _, side in if row.Sides then { "Right", "Left" } else { "" } do
			local limb = model:FindFirstChild(side .. row.Part) or (row.Part == "UpperTorso" and model:FindFirstChild("Torso")) -- Torso: o corpo de reserva
			if not (limb and limb:IsA("BasePart")) then
				continue
			end
			local sign = if side == "Left" then -1 else 1
			local worn = false
			if template then
				local spec = { Part = limb.Name, Offset = { row.Offset[1] * sign, row.Offset[2], row.Offset[3] }, Rot = { 0, (row.Yaw or 0) * sign, 0 } }
				local ok, result = pcall(tools.Gear, folder, model, row.Model, template, spec, row.Size)
				if not ok then
					warn("[CofraoRobo] a peça " .. row.Model .. " não entrou (fica a feita aqui):", result)
				end
				worn = ok and result == true
			end
			if not worn then
				make(folder, limb, row, sign, look, tools)
			end
			limb.Transparency, limb.CastShadow = 1, false
		end
	end
	local head = model:FindFirstChild("Head")
	if head and head:IsA("BasePart") then -- a cara dele é a tela: a cabeça fica (as estrelas de tonto e o golpe olham para ela), sem aparecer
		head.Transparency, head.CastShadow = 1, false
		for _, d in head:GetDescendants() do
			if d:IsA("Decal") then
				d.Transparency = 1
			end
		end
	end
	-- os olhos que o modelo traz são para quando não há tela por cima
	for _, d in folder:GetDescendants() do
		if d:IsA("BasePart") and string.match(d.Name, "^Rosto") then
			d.Transparency = 1
		end
	end
	local torso = model:FindFirstChild("UpperTorso") or model:FindFirstChild("Torso")
	if torso and torso:IsA("BasePart") then
		screen(model, folder, torso, look, tools)
	end
end

return CofraoRobo
