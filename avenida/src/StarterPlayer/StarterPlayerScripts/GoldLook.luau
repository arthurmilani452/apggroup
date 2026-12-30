--[[
	GoldLook (ModuleScript em StarterPlayer > StarterPlayerScripts)
	O ouro de quem já limpou a ficha (Config.Rebirth, o atributo Rebirths do jogador, que é do servidor): uma peça a mais no boneco por vez
	(cordão do pastel, pochete, óculos de camelô, chinelo com meia e o caramelo no ombro), com um brilho de vez em quando. Puro enfeite, em cada tela.
	  • só nos Look.Max mais perto da câmera (a própria pessoa sempre; Look.LowMax com gráficos leves), a até Look.Far studs;
	  • a peça some junto com o membro (esconderijo, primeira pessoa) e não entra onde a fantasia da loja já tem uma;
	  • na hora em que alguém limpa a ficha, um carimbo gigante cai do céu em cima dela, sobe, e ela está de ouro novo, em pé no FICHA LIMPA
	    carimbado no chão. Em "menos movimento" não cai nada: a peça só aparece.
	Sem os modelos no grupo, são formas simples do mesmo tamanho (PLAIN).
	  GoldLook.Start()
	  GoldLook.Scan(eye?)      uma volta agora, olhando de `eye` (o laço chama; as conferências também)
	  GoldLook.Drop(player)    o carimbo gigante em cima dela
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local ModelStore = require(Shared:WaitForChild("ModelStore"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local GoldLook = {}

local R = Config.Rebirth
local L = R.Look
local FOLDER = "OuroFicha"
local GOLD, DARK, RED = Color3.fromRGB(L.Gold[1], L.Gold[2], L.Gold[3]), Color3.fromHex("#D68A1C"), Color3.fromHex("#E8323C")
local player = Players.LocalPlayer

-- a reserva: { forma, cor, tamanho x y z, lugar x y z, giro z }. "O" bola, "C" cilindro de frente para quem olha, "B" bloco
local PLAIN: { [string]: { { any } } } = {
	OuroCordao = { { "B", GOLD, 0.16, 1, 0.16, -0.32, -0.3, -0.58, 28 }, { "B", GOLD, 0.16, 1, 0.16, 0.32, -0.3, -0.58, -28 }, { "B", GOLD, 0.7, 0.5, 0.16, 0, -0.95, -0.62 } },
	OuroPochete = { { "B", DARK, 2.14, 0.24, 1.14, 0, 0, 0.5 }, { "O", GOLD, 1.2, 0.7, 0.6, 0, -0.02, -0.12 } },
	OuroOculos = { { "C", GOLD, 0.56, 0.56, 0.1, -0.32, 0, 0 }, { "C", GOLD, 0.56, 0.56, 0.1, 0.32, 0, 0 }, { "B", GOLD, 0.3, 0.1, 0.08, 0, 0.06, 0 } },
	OuroChinelo = { { "B", GOLD, 1.1, 0.16, 1.5, 0, -0.02, -0.1 }, { "O", GOLD, 1.24, 0.5, 0.6, 0, 0.2, -0.3 } },
	OuroCaramelo = { { "O", GOLD, 0.6, 0.72, 0.6, 0, 0.3, 0 }, { "O", GOLD, 0.52, 0.5, 0.5, 0, 0.84, -0.08 }, { "O", DARK, 0.18, 0.36, 0.2, -0.28, 0.82, 0 }, { "O", DARK, 0.18, 0.36, 0.2, 0.28, 0.82, 0 } },
	OuroCarimbo = { { "B", RED, 2.9, 0.4, 1.4, 0, 0.2, 0 }, { "B", GOLD, 3, 0.4, 1.5, 0, 0.58, 0 }, { "O", DARK, 1, 1.4, 1, 0, 1.4, 0 }, { "O", DARK, 1.2, 1.1, 1.2, 0, 2.1, 0 } },
}
-- o boneco antigo (R6): o membro que faz o papel, quanto o ponto da peça sobe nele, e o tamanho dele
local R6: { [string]: { any } } = {
	UpperTorso = { "Torso", 0.2, Vector3.new(2, 2, 1) },
	LowerTorso = { "Torso", -0.8, Vector3.new(2, 2, 1) },
	LeftFoot = { "Left Leg", -0.85, Vector3.new(1, 2, 1) },
	RightFoot = { "Right Leg", -0.85, Vector3.new(1, 2, 1) },
}

type Worn = { character: Model, count: number, dressed: string, simple: boolean, stock: number, folder: Folder, sparkle: ParticleEmitter? }
local worn: { [Player]: Worn } = {}
local shown: { [Player]: number } = {} -- quantas peças a tela já mostra: a nova espera o carimbo
local dropping: { [Player]: boolean } = {}
local started = false
local simple = false -- na última vestida, alguma peça saiu de blocos: o modelo dela ainda não tinha chegado

local function countOf(who: Player): number
	return if R.Enabled then math.clamp(math.floor(tonumber(who:GetAttribute("Rebirths")) or 0), 0, R.Max) else 0
end

local function lowGfx(): boolean
	return player ~= nil and player:GetAttribute("LowGfx") == true
end

local function plain(name: string): Model
	simple = true
	local model = Instance.new("Model")
	model.Name = name
	for _, row in PLAIN[name] do
		local part = Instance.new("Part")
		part.Name, part.Color, part.Material, part.Reflectance = "Plain", row[2], Enum.Material.SmoothPlastic, 0.08
		part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.CastShadow = true, false, false, false, false
		local at, size = CFrame.new(row[6], row[7], row[8]) * CFrame.Angles(0, 0, math.rad(row[9] or 0)), Vector3.new(row[3], row[4], row[5])
		if row[1] == "O" then
			local mesh = Instance.new("SpecialMesh") -- a bola do Roblox é sempre redonda; a malha estica
			mesh.MeshType, mesh.Parent = Enum.MeshType.Sphere, part
		elseif row[1] == "C" then
			part.Shape = Enum.PartType.Cylinder
			at, size = at * CFrame.Angles(0, math.rad(90), 0), Vector3.new(size.Z, size.Y, size.X)
		end
		part.Size, part.CFrame, part.Parent = size, at, model
	end
	model.WorldPivot = CFrame.identity
	return model
end

-- os membros que a fantasia da loja já veste: só as costas e o peito levam as duas coisas
local function dressed(character: Model): ({ [Instance]: boolean }, string)
	local busy, names = {}, {}
	for _, name in { "Fantasia", "FantasiaProva" } do
		local folder = character:FindFirstChild(name)
		if folder then
			for _, weld in folder:GetDescendants() do
				if weld:IsA("Weld") and weld.Part0 and not busy[weld.Part0] and weld.Part0.Name ~= "UpperTorso" and weld.Part0.Name ~= "Torso" then
					busy[weld.Part0] = true
					table.insert(names, weld.Part0.Name)
				end
			end
		end
	end
	table.sort(names)
	return busy, table.concat(names, " ")
end

-- a peça presa no membro, do tamanho dele, sumindo e voltando com ele
local function wearPiece(folder: Folder, character: Model, spec: any, busy: { [Instance]: boolean }): BasePart?
	local limb = character:FindFirstChild(spec.Part)
	local ref, lift = Vector3.new(spec.Size[1], spec.Size[2], spec.Size[3]), 0
	if not limb and R6[spec.Part] then
		local as = R6[spec.Part]
		limb, lift, ref = character:FindFirstChild(as[1]), as[2], as[3]
	end
	if not (limb and limb:IsA("BasePart")) or busy[limb] then
		return nil
	end
	local k = limb.Size / ref
	if spec.Part == "Head" and limb.Size.X > limb.Size.Y * 1.5 then
		k = Vector3.one -- a cabeça do boneco antigo é uma peça de 2 x 1 com a malha redonda por cima
	end
	local model = FX.Prop(spec.Model) or plain(spec.Model)
	model:ScaleTo(math.clamp((k.X + k.Z) / 2, 0.5, 2.5))
	model:PivotTo(limb.CFrame * CFrame.new(Vector3.new(spec.At[1], spec.At[2] + lift, spec.At[3]) * k))
	local parts: { [BasePart]: number } = {}
	local first: BasePart? = nil
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part.Name ~= "Pivot" then
			local weld = Instance.new("Weld")
			weld.Part0, weld.Part1, weld.C0, weld.Parent = limb, part, limb.CFrame:ToObjectSpace(part.CFrame), part
			part.Anchored, part.Massless = false, true
			parts[part] = part.Transparency
			first = first or part
			part.Parent = folder
		end
	end
	model:Destroy()
	local function follow()
		for part, own in parts do
			part.Transparency = if limb.Transparency >= 0.99 then 1 else own
		end
	end
	follow()
	local link = limb:GetPropertyChangedSignal("Transparency"):Connect(follow)
	folder.Destroying:Once(function()
		link:Disconnect()
	end)
	return first
end

local function takeOff(who: Player)
	local look = worn[who]
	if look then
		worn[who] = nil
		look.folder:Destroy()
	end
end

local function dress(who: Player, character: Model, count: number)
	local busy, names = dressed(character)
	local look = worn[who]
	if look and look.character == character and look.count == count and look.dressed == names and (not look.simple or look.stock == ModelStore.Stock()) and look.folder.Parent == character then
		return
	end
	takeOff(who)
	simple = false
	local folder = Instance.new("Folder")
	folder.Name = FOLDER
	local first: BasePart? = nil
	for i = 1, count do
		for _, spec in R.Pieces[i] do
			first = wearPiece(folder, character, spec, busy) or first
		end
	end
	local sparkle: ParticleEmitter? = nil
	if first then
		local e = Instance.new("ParticleEmitter")
		e.Name, e.Texture, e.Rate, e.LightEmission = "Brilho", "rbxasset://textures/particles/sparkles_main.dds", 0, 1
		e.Lifetime, e.Speed, e.SpreadAngle = NumberRange.new(0.35, 0.7), NumberRange.new(0.6, 1.6), Vector2.new(180, 180)
		e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.4, 0.32), NumberSequenceKeypoint.new(1, 0) })
		e.Color, e.Rotation, e.RotSpeed = ColorSequence.new(GOLD, Color3.new(1, 1, 1)), NumberRange.new(0, 360), NumberRange.new(-120, 120)
		e.Parent = first
		sparkle = e
	end
	folder.Parent = character
	worn[who] = { character = character, count = count, dressed = names, simple = simple, stock = ModelStore.Stock(), folder = folder, sparkle = sparkle }
end

function GoldLook.Scan(eye: Vector3?)
	local camera = workspace.CurrentCamera
	local from = eye or (camera and camera.CFrame.Position)
	if not from then
		return
	end
	local near: { { who: Player, character: Model, distance: number } } = {}
	local here: { [Player]: boolean } = {}
	for _, who in Players:GetPlayers() do
		here[who] = true
		local count = countOf(who)
		local before = shown[who]
		if before == nil then
			shown[who] = count -- a primeira vez que se olha: já era de ouro
		elseif count ~= before and not dropping[who] then
			if count > before then
				dropping[who] = true
				task.spawn(GoldLook.Drop, who)
			else
				shown[who] = count
			end
		end
		local character = who.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if character and character.Parent and root and root:IsA("BasePart") and shown[who] > 0 then
			local distance = if who == player then 0 else (root.Position - from).Magnitude
			if distance <= L.Far + (if worn[who] then L.Keep else 0) then
				table.insert(near, { who = who, character = character, distance = distance })
			end
		end
	end
	table.sort(near, function(a, b)
		return a.distance < b.distance
	end)
	local keep: { [Player]: boolean } = {}
	for i = 1, math.min(#near, if lowGfx() then L.LowMax else L.Max) do
		local one = near[i]
		keep[one.who] = true
		dress(one.who, one.character, shown[one.who])
	end
	for who in worn do
		if not keep[who] then
			takeOff(who)
		end
	end
	for who in shown do
		if not here[who] then
			shown[who], dropping[who] = nil, nil
		end
	end
end

-- o FICHA LIMPA de tinta vermelha no chão, que vai sumindo
local function ink(at: CFrame, wide: number)
	local S = L.Stamp
	local part = FX.Block(FX.Folder(), Vector3.new(wide, 0.05, wide * 0.42), L.Gold)
	part.Name, part.Transparency, part.CFrame = "FichaLimpa", 1, at * CFrame.new(0, 0.04, 0)
	local gui = UI.create("SurfaceGui", { Name = "Ink", Adornee = part, Face = Enum.NormalId.Top, SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud, PixelsPerStud = 40, LightInfluence = 0.6, Parent = part })
	local frame = UI.create("CanvasGroup", { Name = "Mark", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Skin = false, Parent = gui })
	UI.create("Frame", { Name = "Rim", Position = UDim2.fromScale(0.03, 0.07), Size = UDim2.fromScale(0.94, 0.86), BackgroundTransparency = 1, Skin = false, Parent = frame }, { UI.corner(34), UI.border(RED, 14) })
	UI.create("TextLabel", { Name = "Text", Position = UDim2.fromScale(0.09, 0.2), Size = UDim2.fromScale(0.82, 0.6), BackgroundTransparency = 1, Font = UI.TitleFont, Text = Locale.T("REBIRTH_TITLE"), TextColor3 = RED, TextScaled = true, Parent = frame })
	task.delay(S.Print, function()
		local tween = TweenService:Create(frame, TweenInfo.new(0.8), { GroupTransparency = 1 })
		tween.Completed:Once(function()
			part:Destroy()
		end)
		tween:Play()
	end)
end

function GoldLook.Drop(who: Player)
	local S = L.Stamp
	local function finish()
		shown[who], dropping[who] = countOf(who), nil
		GoldLook.Scan()
	end
	if who == player then -- primeiro a festa da tela; a do mundo é para ser vista
		local gui = player:FindFirstChildOfClass("PlayerGui")
		local limit = os.clock() + S.Wait
		while gui and gui:FindFirstChild("RebirthPanel", true) and os.clock() < limit do
			task.wait(0.1)
		end
	end
	task.wait(S.Settle) -- o servidor acabou de levar a pessoa para a frente da base
	local character = who.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local camera = workspace.CurrentCamera
	if UI.lessMotion() or not (root and root:IsA("BasePart") and camera) or (root.Position - camera.CFrame.Position).Magnitude > L.Far then
		finish()
		return
	end
	local human = (character :: Model):FindFirstChildOfClass("Humanoid")
	local floor = root.Position - Vector3.new(0, root.Size.Y / 2 + (if human then human.HipHeight else 2), 0)
	local _, yaw = root.CFrame:ToOrientation()
	local ground = CFrame.new(floor) * CFrame.Angles(0, yaw, 0)
	local stamp = FX.Prop("OuroCarimbo") or plain("OuroCarimbo")
	stamp:ScaleTo(S.Scale)
	stamp.Parent = FX.Folder()
	local function slide(from: number, to: number, seconds: number, power: number)
		local start = os.clock()
		while stamp.Parent do
			local t = math.min(1, (os.clock() - start) / seconds)
			stamp:PivotTo(ground * CFrame.new(0, from + (to - from) * t ^ power, 0))
			if t >= 1 then
				break
			end
			task.wait()
		end
	end
	slide(S.High, 0, S.Fall, 2)
	FX.Sound("Hit_Guard", floor, 1.3, 0.75)
	local distance = (floor - camera.CFrame.Position).Magnitude
	if distance < 45 then
		Juice.Shake(if who == player then 0.5 else 0.25, 0.3)
	end
	for i = 0, 5 do -- a poeira do baque, em volta
		local turn = ground * CFrame.Angles(0, i * math.pi / 3, 0)
		FX.Puff(turn * CFrame.new(0, 0.6, -S.Scale), S.Dust, 0.6)
	end
	finish()
	ink(ground, S.Scale * 3)
	task.wait(S.Stay)
	FX.Puff(CFrame.lookAlong(floor + Vector3.new(0, 3, 0), Vector3.yAxis), Config.Trophies.Burst, 1)
	FX.Sound("Legendary", floor)
	slide(0, S.High, S.Rise, 2)
	stamp:Destroy()
end

function GoldLook.Start()
	if started or not R.Enabled then
		return
	end
	started = true
	task.spawn(function()
		local next = 0
		while true do
			local ok, err = pcall(GoldLook.Scan)
			if not ok then
				warn("[GoldLook]", err)
				task.wait(5)
			end
			if os.clock() >= next then
				next = os.clock() + L.Shine.Every
				if not lowGfx() and not UI.lessMotion() then
					for _, look in worn do
						if look.sparkle and (look.sparkle.Parent :: BasePart).Transparency < 1 then
							look.sparkle:Emit(L.Shine.Count)
						end
					end
				end
			end
			task.wait(L.Scan)
		end
	end)
end

return GoldLook
