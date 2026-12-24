--[[
	ShineStreet (ModuleScript em StarterPlayer > StarterPlayerScripts): a rua fica sabendo que uma loja tem item dourado ou arco-íris na vitrine
	(Config.Loot.Shine.Street), só na tela de cada um. Uma loja mostra uma coisa por vez, a do melhor item dela:
	  • no telhado, um boneco inflável gigante do próprio item, enchido por um ventilador e preso com três cordas numa boia. Ele levanta meio
	    torto, balança e fica; se é arco-íris, tem um arco-íris de brinquedo atrás;
	  • na calçada, perto da porta, um cavalete com cartaz de mercado escrito à mão: "HOJE TEM!", o nome do item e uma gracinha.
	Alguém levou: as cordas arrebentam, o boneco esvazia voando como bexiga solta e o cartaz leva o carimbo "JÁ ERA!" antes de ir embora. A
	rodada virou e ninguém pegou: ele murcha no lugar. A polícia devolveu o item: tudo volta.
	  ShineStreet.Start()
	  ShineStreet.Shows(): { { Shop, Shine, Item, Giant, Board } }   o que está de pé agora (as conferências usam)
	O servidor só põe a etiqueta e o atributo Shine no LootItem (Game/Loot). Nada aqui tem colisão. Gráficos leves: sem luz, brilhinhos e
	fumaça, e o boneco fica parado. Menos movimento: aparece e some sem pular nem voar. Modelos: art/blender/Brilho.py; sem eles, peças simples.
]]

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local ShineRules = require(Shared:WaitForChild("ShineRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local ShineFX = require(script.Parent:WaitForChild("ShineFX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local ShineStreet = {}

local W = Config.Loot.Shine.Street
local TAG = "Shine"
-- do desenho dos modelos (art/blender/Brilho.py): onde cada corda amarra no tijolo, e a folha amarela do cavalete
local BRICKS = { { 7.3, 214 }, { 7.3, 326 }, { 7.0, 90 } }
local RING = { Radius = 5, Top = 0.7 }
local PAPER = { High = 4.75, Out = -0.16, Tilt = 11, Down = -2.2, Front = -0.26, Roll = { 1.6, -1.4 }, Size = Vector3.new(2.9, 3.5, 0.05) }
local INK = { Red = Color3.fromRGB(206, 24, 30), Blue = Color3.fromRGB(26, 34, 104), Paper = Color3.fromRGB(255, 222, 56) }
local ROPE = Color3.fromRGB(246, 236, 210)
local PUFF = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 5, Life = 0.7, Speed = 7, Spread = 24, Size = { 1.2, 3.4 }, Alpha = 0.35, Color = { 255, 255, 255 }, Glow = 0.15, Rise = 2, Drag = 2 }
local BOARD = { Wait = 0.35, In = 0.42, Stamp = 0.18, Shake = 0.5, Out = 0.36 }

-- um modelo em peças, para esticar e achatar: onde cada uma fica contando do meio da base, no tamanho certo
type Body = { model: Model, parts: { BasePart }, rel: { CFrame }, size: { Vector3 }, at: { CFrame }, k: Vector3?, high: number, wide: number }
type Show = {
	shop: string, item: Instance, shine: string, phase: string, t0: number, taken: boolean,
	root: CFrame, giant: Body, belt: BasePart, ropes: { Beam }, lights: { PointLight }, glints: ParticleEmitter?, undress: () -> (),
	set: { { model: Model, at: CFrame, scale: number } }, -- a boia e o arco-íris: crescem e encolhem por inteiro
	board: Model, boardAt: CFrame, boardFit: number, stamps: { UIScale }, stamped: boolean, puffed: number, all: Folder,
}

local player = Players.LocalPlayer
local items: { [string]: { [Instance]: boolean } } = {} -- os LootItem com a etiqueta, por loja
local shows: { [string]: Show } = {}
local waiting: { [string]: boolean } = {} -- a loja que vai conferir no fim deste quadro
local loop: RBXScriptConnection? = nil

local function low(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function calm(): boolean
	return player:GetAttribute("LessMotion") == true
end

local function bigShop(shop: string): boolean
	return Config.Shops[shop] ~= nil
end

---------------------------------------------------------------------
-- As contas do movimento
---------------------------------------------------------------------

-- vai um pouco além de 1 e volta
local function back(p: number): number
	local q = p - 1
	return 1 + 2.7 * q * q * q + 1.7 * q * q
end

-- enchendo, `p` de 0 a 1: quanto ele tem de cada lado e quantos graus está torto. Sobe mole, para um lado e para o outro, passa do tamanho e assenta
local function filling(p: number): (Vector3, number)
	if p < 0.6 then
		local q = p / 0.6
		local up = q * q * (3 - 2 * q)
		local wide = 0.55 + 0.4 * up + 0.24 * math.sin(q * math.pi)
		return Vector3.new(wide, 0.05 + 1.07 * up, wide), math.sin(q * math.pi * 3) * 15 * (1 - q)
	end
	local q = (p - 0.6) / 0.4
	local wave = math.exp(-3.4 * q) * math.cos(q * math.pi * 2.5)
	return Vector3.new(1 - 0.05 * wave, 1 + 0.12 * wave, 1 - 0.05 * wave), 0
end

---------------------------------------------------------------------
-- As peças
---------------------------------------------------------------------

-- o modelo do Blender com o pivô de volta na origem do desenho (a peça Pivot): o que chega ao jogo tem o pivô no meio da caixa (Game/Models)
local function made(name: string): Model?
	local model = FX.Prop(name)
	local pivot = model and model:FindFirstChild("Pivot", true)
	if model and pivot and pivot:IsA("BasePart") then
		model.PrimaryPart = nil
		model.WorldPivot = pivot.CFrame
		pivot:Destroy()
	end
	return model
end

-- a cópia do item, com o lado maior de `big` studs e a origem no meio da base
local function giantOf(item: Instance, big: number): Body
	local name = item:GetAttribute("Model3D")
	local model = if type(name) == "string" then made(name) else nil
	if not model then -- o modelo do item não foi enviado: uma bexiga
		model = Instance.new("Model")
		FX.Block(model, Vector3.new(3, 3, 3), { 255, 220, 120 }, Enum.PartType.Ball)
	end
	local frame = (model :: Model):GetPivot()
	local body: Body = { model = model :: Model, parts = {}, rel = {}, size = {}, at = {}, k = nil, high = 1, wide = 1 }
	local min, max = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, d in (model :: Model):GetDescendants() do
		if d:IsA("BasePart") then
			local rel = frame:ToObjectSpace(d.CFrame)
			local x, y, z = rel.XVector * d.Size.X / 2, rel.YVector * d.Size.Y / 2, rel.ZVector * d.Size.Z / 2
			local half = x:Abs() + y:Abs() + z:Abs()
			min, max = min:Min(rel.Position - half), max:Max(rel.Position + half)
			table.insert(body.parts, d)
			table.insert(body.rel, rel)
			table.insert(body.size, d.Size)
		end
	end
	local box = max - min
	local k = big / math.max(box.X, box.Y, box.Z, 0.1)
	local foot = CFrame.new((min.X + max.X) / 2, min.Y, (min.Z + max.Z) / 2)
	for i, rel in body.rel do
		local at = foot:ToObjectSpace(rel)
		body.rel[i] = CFrame.new(at.Position * k) * at.Rotation
		body.size[i] *= k
	end
	body.high, body.wide = box.Y * k, math.max(box.X, box.Z) * k
	body.model.Name = "Gigante"
	return body
end

-- põe o corpo em `frame` (o meio da base), esticado `k` de cada lado
local function pose(body: Body, frame: CFrame, k: Vector3)
	local resize = body.k ~= k
	for i, part in body.parts do
		local rel = body.rel[i]
		if resize then
			part.Size = body.size[i] * Vector3.new((rel.XVector * k).Magnitude, (rel.YVector * k).Magnitude, (rel.ZVector * k).Magnitude)
		end
		body.at[i] = frame * CFrame.new(rel.Position * k) * rel.Rotation
	end
	body.k = k
	Workspace:BulkMoveTo(body.parts, body.at, Enum.BulkMoveMode.FireCFrameChanged)
end

-- a boia com o ventilador, ou duas rodas deitadas enquanto ela não foi enviada
local function ringModel(): Model
	local ring = made("BaseInflavel")
	if ring then
		return ring
	end
	local model = Instance.new("Model")
	for i, look in { { 11.6, 1.3, { 240, 60, 66 } }, { 9.4, 1.4, { 255, 250, 240 } } } do
		local part = FX.Block(model, Vector3.new(look[2] :: number, look[1] :: number, look[1] :: number), look[3] :: any, Enum.PartType.Cylinder)
		part.CFrame = CFrame.new(0, (look[2] :: number) / 2, 0) * CFrame.Angles(0, 0, math.rad(90))
		part.Name = "Boia" .. i
	end
	FX.Block(model, Vector3.new(1.6, 2.6, 2.6), { 255, 196, 44 }, Enum.PartType.Cylinder).CFrame = CFrame.new(7, 1.5, 0.6)
	model.WorldPivot = CFrame.identity
	return model
end

local function write(paper: Instance, name: string, text: string, at: number, tall: number, color: Color3, turn: number): TextLabel
	local label = Instance.new("TextLabel")
	label.Name = name
	label.BackgroundTransparency = 1
	label.AnchorPoint = Vector2.new(0.5, 0.5)
	label.Position = UDim2.fromScale(0.5, at)
	label.Size = UDim2.fromScale(0.9, tall)
	label.Font = Enum.Font.PermanentMarker
	label.TextScaled = true
	label.TextWrapped = true
	label.TextColor3 = color
	label.Text = text
	label.Rotation = turn
	label.Parent = paper
	return label
end

-- o cavalete, com as duas folhas escritas (quem vem e quem volta). Devolve também os carimbos
local function boardModel(item: Instance, shine: string): (Model, { UIScale })
	local model = made("CavaleteOferta")
	if not model then
		local blocks = Instance.new("Model")
		for s = 0, 1 do
			local face = CFrame.Angles(0, math.pi * s, 0) * CFrame.new(0, PAPER.High, PAPER.Out) * CFrame.Angles(math.rad(PAPER.Tilt), 0, 0)
			FX.Block(blocks, Vector3.new(3.5, 4.9, 0.2), { 206, 142, 84 }).CFrame = face * CFrame.new(0, -2.4, 0)
			FX.Block(blocks, Vector3.new(3, 3.6, 0.1), { 255, 222, 56 }).CFrame = face * CFrame.new(0, -2.2, -0.13)
		end
		blocks.WorldPivot = CFrame.identity
		model = blocks
	end
	local board = model :: Model
	local base = board:GetPivot()
	local name = ShineRules.Name(Locale.T, tostring(item:GetAttribute("Item")), shine)
	local slot = tonumber(item:GetAttribute("Slot")) or 1
	local stamps = {}
	for s = 1, 2 do
		local sheet = FX.Block(board, PAPER.Size, { 255, 222, 56 })
		sheet.Name, sheet.Transparency = "Folha" .. s, 1
		sheet.CFrame = base * CFrame.Angles(0, math.pi * (s - 1), 0) * CFrame.new(0, PAPER.High, PAPER.Out) * CFrame.Angles(math.rad(PAPER.Tilt), 0, 0)
			* CFrame.new(0, PAPER.Down, PAPER.Front) * CFrame.Angles(0, 0, math.rad(PAPER.Roll[s]))
		local gui = Instance.new("SurfaceGui")
		gui.Name = "Cartaz"
		gui.Face = Enum.NormalId.Front
		gui.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
		gui.CanvasSize = Vector2.new(435, 525)
		gui.LightInfluence = 0.7
		gui.MaxDistance = 170
		gui.Parent = sheet
		write(gui, "Hoje", Locale.T("SHINE_TODAY"), 0.17, 0.26, INK.Red, -3)
		write(gui, "Item", UI.upper(name), 0.53, 0.42, INK.Blue, 1.5)
		write(gui, "Graca", Locale.T("SHINE_JOKE_" .. (slot % 3 + 1)), 0.87, 0.13, INK.Red, -1.5)
		-- o carimbo de quando alguém leva: some até lá
		local stamp = Instance.new("Frame")
		stamp.Name = "Carimbo"
		stamp.AnchorPoint = Vector2.new(0.5, 0.5)
		stamp.Position, stamp.Size, stamp.Rotation = UDim2.fromScale(0.5, 0.5), UDim2.fromScale(0.98, 0.34), -14
		stamp.BackgroundColor3 = INK.Paper
		stamp.Visible, stamp.ZIndex = false, 2
		stamp.Parent = gui
		UI.create("UICorner", { CornerRadius = UDim.new(0.14, 0), Parent = stamp })
		UI.create("UIStroke", { Color = INK.Red, Thickness = 14, Parent = stamp })
		write(stamp, "Texto", Locale.T("SHINE_GONE"), 0.5, 0.84, INK.Red, 0).ZIndex = 3
		table.insert(stamps, UI.create("UIScale", { Scale = 1, Parent = stamp }))
	end
	board.Name = "Cavalete"
	return board, stamps
end

---------------------------------------------------------------------
-- Montar e desmontar
---------------------------------------------------------------------

local function open(shop: string, item: Instance, shine: string): Show
	local spot = W.Spots[shop]
	local big = if bigShop(shop) then W.Big[1] else W.Big[2]
	local unit = big / W.Big[1]
	local rainbow = shine == "ArcoIris"
	local side = if spot.Roof[3] > 0 then 1 else -1
	local folder = Instance.new("Folder")
	folder.Name = "Brilho_" .. shop
	-- de frente para a rua, virado para quem chega da base
	local root = CFrame.new(spot.Roof[1], spot.Roof[2], spot.Roof[3]) * CFrame.Angles(0, math.rad(if side > 0 then W.Turn else 180 - W.Turn), 0)
	local giant = giantOf(item, big * (if rainbow then 0.8 else 1)) -- na frente do arco-íris ele é menor: o arco aparece em volta
	local set = {}

	local ring = ringModel()
	local fit = math.clamp((giant.wide / 2 + 1) / RING.Radius, 0.62 * unit, 1.1 * unit)
	table.insert(set, { model = ring, at = root, scale = fit })
	if rainbow then
		local arc = made("ArcoIris")
		if arc then
			table.insert(set, { model = arc, at = root * CFrame.new(0, 0, W.Arch.Behind * unit), scale = W.Arch.Size * unit })
		end
	end
	for _, piece in set do
		piece.model:ScaleTo(piece.scale)
		piece.model:PivotTo(piece.at)
		piece.model.Parent = folder
	end

	-- o cinto: a peça fantasma que anda com o boneco e segura as cordas e os brilhinhos
	local stand = root * CFrame.new(0, RING.Top * fit, 0)
	local belt = FX.Block(folder, Vector3.new(giant.wide * 0.8, giant.high * 0.9, giant.wide * 0.6), { 255, 255, 255 })
	belt.Name, belt.Transparency = "Cinto", 1
	local ropes = {}
	for i, brick in BRICKS do
		local angle = math.rad(brick[2])
		local away = Vector3.new(math.cos(angle), 0, math.sin(angle))
		local top = UI.create("Attachment", { Name = "Corda" .. i, Position = Vector3.new(away.X * giant.wide * 0.34, giant.high * 0.06, away.Z * giant.wide * 0.12), Parent = belt })
		local foot = FX.Block(folder, Vector3.one * 0.1, { 255, 255, 255 })
		foot.Name, foot.Transparency = "Amarra" .. i, 1
		foot.CFrame = root * CFrame.new(away * brick[1] * fit + Vector3.new(0, 0.9 * fit, 0))
		table.insert(ropes, UI.create("Beam", {
			Name = "Corda", Attachment0 = top, Attachment1 = UI.create("Attachment", { Parent = foot }), Width0 = 0.2, Width1 = 0.2, FaceCamera = true, Segments = 1,
			Color = ColorSequence.new(ROPE), Transparency = NumberSequence.new(0), LightInfluence = 1, Enabled = false, Parent = folder,
		}))
	end
	local color = Color3.new(ShineRules.Glow(shine, os.clock()))
	local lights, glints = {}, nil
	if not low() then
		for s = -1, 1, 2 do -- os refletores: na frente, um de cada lado do pé (dentro dele a luz não pegaria no lado de fora)
			local lamp = FX.Block(folder, Vector3.one * 0.1, { 255, 255, 255 })
			lamp.Name, lamp.Transparency = "Refletor", 1
			lamp.CFrame = stand * CFrame.new(s * (giant.wide / 2 + 2.5 * unit), giant.high * 0.35, -(giant.wide / 2 + 4 * unit))
			table.insert(lights, UI.create("PointLight", { Color = color, Range = W.Light.Range * unit, Brightness = W.Light.Brightness, Shadows = false, Enabled = false, Parent = lamp }))
		end
		glints = UI.create("ParticleEmitter", {
			Texture = "rbxasset://textures/particles/sparkles_main.dds", Rate = 6, Lifetime = NumberRange.new(0.6, 1.1), Speed = NumberRange.new(0.4, 1.6),
			SpreadAngle = Vector2.new(180, 180), Rotation = NumberRange.new(-30, 30), LightEmission = 1, LightInfluence = 0, Transparency = NumberSequence.new(0),
			Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.35, 2.6 * unit), NumberSequenceKeypoint.new(1, 0) }),
			Color = ColorSequence.new(Color3.new(1, 1, 1), color), Enabled = false, Parent = belt,
		})
	end

	-- o cavalete fica de lado para a calçada: uma folha para quem vem da base e a outra para quem volta
	local board, stamps = boardModel(item, shine)
	local boardAt = CFrame.new(spot.Board[1], W.Floor, spot.Board[2]) * CFrame.Angles(0, math.rad(90 - 24 * side), 0)
	if #lights > 0 then
		local lamp = FX.Block(board, Vector3.one * 0.1, { 255, 255, 255 })
		lamp.Name, lamp.Transparency = "Luz", 1
		lamp.CFrame = board:GetPivot() * CFrame.new(0, 4, -3)
		UI.create("PointLight", { Color = Color3.fromRGB(255, 226, 150), Range = 9, Brightness = 1.4, Shadows = false, Parent = lamp })
	end

	giant.model.Parent = folder
	folder.Parent = FX.Folder()
	pose(giant, stand, Vector3.one)
	belt.CFrame = stand * CFrame.new(0, giant.high / 2, 0)
	local undress = ShineFX.Dress(giant.model, shine, true)
	return {
		shop = shop, item = item, shine = shine, phase = "enche", t0 = os.clock(), taken = false, root = stand, giant = giant, belt = belt, ropes = ropes,
		lights = lights, glints = glints, undress = undress, set = set, board = board, boardAt = boardAt, boardFit = W.Stand[if bigShop(shop) then 1 else 2], stamps = stamps, stamped = false, puffed = 0, all = folder,
	}
end

local function close(show: Show)
	show.undress()
	show.all:Destroy()
	show.board:Destroy()
	if shows[show.shop] == show then
		shows[show.shop] = nil
	end
end

local function lit(show: Show, on: boolean)
	for _, rope in show.ropes do
		rope.Enabled = on
	end
	for _, light in show.lights do
		light.Enabled = on
	end
	if show.glints then
		show.glints.Enabled = on
	end
end

-- o boneco em `frame`, com o cinto junto
local function stand(show: Show, frame: CFrame, k: Vector3)
	pose(show.giant, frame, k)
	show.belt.CFrame = frame * CFrame.new(0, show.giant.high / 2 * k.Y, 0)
end

local function resize(show: Show, k: number)
	for _, piece in show.set do
		if k > 0.02 then
			piece.model:ScaleTo(piece.scale * k)
			piece.model:PivotTo(piece.at)
			piece.model.Parent = show.all
		else
			piece.model.Parent = nil
		end
	end
end

local function hop(show: Show, k: number, up: number, tip: number)
	if k > 0.02 then
		show.board:ScaleTo(k * show.boardFit)
		show.board:PivotTo(show.boardAt * CFrame.new(0, up, 0) * CFrame.Angles(0, 0, math.rad(tip)))
		show.board.Parent = show.all
	else
		show.board.Parent = nil
	end
end

---------------------------------------------------------------------
-- Um quadro
---------------------------------------------------------------------

local function stepBoard(show: Show, t: number, still: boolean)
	if show.phase == "enche" or show.phase == "fica" then
		local p = math.clamp((t - BOARD.Wait) / BOARD.In, 0, 1)
		if show.phase == "enche" or not show.board.Parent then
			hop(show, if p <= 0 then 0 elseif still or p >= 1 then 1 else math.max(back(p), 0.03), if still then 0 else math.sin(p * math.pi) * 1.5, 0)
		end
		return
	end
	-- alguém levou: o carimbo cai na folha e o cavalete treme; ninguém levou: vai embora logo
	local leave = if show.taken then W.Gone else 0.25
	if show.taken and not show.stamped then
		show.stamped = true
		for _, scale in show.stamps do
			(scale.Parent :: GuiObject).Visible = true
		end
		FX.Sound("Hit_Chinelo", show.boardAt.Position, 0.5)
	end
	if t < leave then
		if show.taken then
			for _, scale in show.stamps do
				scale.Scale = if still then 1 else 1 + 1.6 * math.max(0, 1 - t / BOARD.Stamp) ^ 2
			end
			local shake = if still then 0 else math.max(0, 1 - t / BOARD.Shake)
			hop(show, 1, 0, math.sin(t * 40) * 5 * shake)
		end
	else
		local p = math.min((t - leave) / BOARD.Out, 1)
		hop(show, if still or p >= 1 then 0 else 1 - p * p, if still then 0 else math.sin(p * math.pi) * 1.8, 0)
	end
end

-- devolve se ele continua
local function step(show: Show, now: number, near: boolean): boolean
	local t, still = now - show.t0, calm()
	if show.shine == "ArcoIris" then
		for i, light in show.lights do -- cada refletor numa cor
			light.Color = Color3.new(ShineRules.Glow(show.shine, now + i * 2))
		end
	end
	stepBoard(show, t, still)
	if show.phase == "enche" then
		local p = math.clamp(t / W.Fill, 0, 1)
		local k, tip = filling(p)
		if still then
			k, tip = Vector3.one * math.clamp(p * 3, 0.05, 1), 0
		end
		stand(show, show.root * CFrame.Angles(0, 0, math.rad(tip)), k)
		resize(show, if still then 1 else back(math.clamp(p * 2.6, 0, 1)))
		if p >= 0.6 and show.puffed == 0 then
			show.puffed = 1
			lit(show, true)
			FX.Sound("Boing", show.root.Position, 0.5, 0.8)
		end
		if p >= 1 and t > BOARD.Wait + BOARD.In then
			show.phase = "fica"
		end
		return true
	elseif show.phase == "fica" then
		if near and not still and not low() then
			-- o vento: balança preso no pé, cada loja no tempo dela
			local slow = now * 1.35 + show.root.Position.X
			local lean = CFrame.Angles(math.rad(math.sin(slow * 0.8) * W.Sway * 0.6), math.rad(math.sin(slow * 0.5) * W.Sway), math.rad(math.sin(slow) * W.Sway))
			local breath = math.sin(slow * 1.7) * 0.012
			stand(show, show.root * lean, Vector3.new(1 - breath, 1 + breath, 1 - breath))
		elseif show.giant.k ~= Vector3.one then
			stand(show, show.root, Vector3.one)
		end
		return true
	elseif show.phase == "voa" then
		local p = math.clamp(t / W.Empty, 0, 1)
		if p < 1 then
			local turn = p * math.pi * 6
			local size = Vector3.one * math.max(0.06, (1 - p) ^ 0.8)
			local wide = show.giant.high * 0.35
			local at = show.root * CFrame.new(math.sin(turn) * wide * (0.3 + p), show.giant.high / 2 + p * 22 + math.sin(turn * 1.4) * 1.5, (math.cos(turn) - 1) * wide * p)
			local spin = CFrame.Angles(turn * 0.8, turn * 0.6, turn * 1.1)
			stand(show, at * spin * CFrame.new(0, -show.giant.high / 2 * size.Y, 0), size)
			if near and t > show.puffed * 0.13 then
				show.puffed += 1
				FX.Puff(at * spin * CFrame.Angles(math.rad(-90), 0, 0), PUFF)
			end
		else
			show.giant.model.Parent = nil
		end
		resize(show, 1 - math.clamp((t - 0.5) / 0.4, 0, 1) ^ 2)
	else -- murcha no lugar
		local p = math.clamp(t / (W.Empty * 0.5), 0, 1)
		local flat = 1 - p * p
		stand(show, show.root * CFrame.Angles(0, 0, math.rad(if still then 0 else math.sin(p * 9) * 9 * p)), Vector3.new(1 - 0.4 * p, math.max(flat, 0.04), 1 - 0.4 * p))
		if p >= 1 then
			show.giant.model.Parent = nil
		end
		resize(show, 1 - math.clamp((p - 0.7) / 0.3, 0, 1) ^ 2)
	end
	return t < (if show.taken then W.Gone else 0.25) + BOARD.Out + 0.1 or t < W.Empty + 0.1
end

---------------------------------------------------------------------
-- Quem está na vitrine
---------------------------------------------------------------------

local function best(shop: string): (Instance?, string?)
	local top, kind, score = nil, nil, 0
	for item in items[shop] or {} do
		local shine = ShineRules.Of(item:GetAttribute("Shine"))
		if shine and item:GetAttribute("Taken") ~= true and item:GetAttribute("Absent") ~= true and item:IsDescendantOf(Workspace) then
			local worth = ShineRules.Worth(1000, Config.Loot.Value[item:GetAttribute("Rarity")] or 1, shine) + (if shine == "ArcoIris" then 1e6 else 0)
			if worth > score then
				top, kind, score = item, shine, worth
			end
		end
	end
	return top, kind
end

local refresh: (string) -> ()

local function tick()
	local now = os.clock()
	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	for shop, show in shows do
		local ok, on = pcall(step, show, now, (show.root.Position - eye).Magnitude < W.Near)
		if not ok or not on then
			if not ok then
				warn("[ShineStreet]", on)
			end
			close(show)
			refresh(shop) -- pode ter outro, ou a polícia devolveu
		end
	end
	if next(shows) == nil and loop then
		loop:Disconnect()
		loop = nil
	end
end

local function check(shop: string)
	waiting[shop] = nil
	local item, shine = best(shop)
	local show = shows[shop]
	if show then
		local here = show.phase == "enche" or show.phase == "fica"
		if here and (show.item ~= item or show.shine ~= shine) then
			show.taken = show.item:GetAttribute("Taken") == true
			show.phase, show.t0, show.puffed = if show.taken and not calm() then "voa" else "murcha", os.clock(), 0
			lit(show, false)
			hop(show, 1, 0, 0)
			FX.Sound(if show.taken then "Slip" else "Smoke", show.root.Position, 0.6, 1.2)
		end
		return
	end
	if item and shine and W.Spots[shop] then
		shows[shop] = open(shop, item, shine)
		FX.Sound("Smoke", shows[shop].root.Position, 0.6, 0.8)
		if not loop then
			loop = RunService.Heartbeat:Connect(tick)
		end
	end
end

function refresh(shop: string)
	if not waiting[shop] then
		waiting[shop] = true
		task.defer(check, shop)
	end
end

function ShineStreet.Shows(): { any }
	local list = {}
	for shop, show in shows do
		table.insert(list, { Shop = shop, Shine = show.shine, Item = show.item, Phase = show.phase, Giant = show.giant.model, Board = show.board })
	end
	return list
end

function ShineStreet.Start()
	local watched: { [Instance]: boolean } = setmetatable({}, { __mode = "k" }) :: any
	local function added(item: Instance)
		local shop = item:GetAttribute("ShopId")
		if type(shop) ~= "string" or item:GetAttribute("Slot") == nil then
			return -- é o que vai nas costas ou caiu no chão: só veste (ShineFX)
		end
		items[shop] = items[shop] or {}
		items[shop][item] = true
		if not watched[item] then
			watched[item] = true
			for _, name in { "Taken", "Absent", "Shine" } do
				item:GetAttributeChangedSignal(name):Connect(function()
					refresh(shop)
				end)
			end
		end
		refresh(shop)
	end
	CollectionService:GetInstanceAddedSignal(TAG):Connect(added)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(function(item: Instance)
		local shop = item:GetAttribute("ShopId")
		if type(shop) == "string" and items[shop] then
			items[shop][item] = nil
			refresh(shop)
		end
	end)
	for _, item in CollectionService:GetTagged(TAG) do
		added(item)
	end
end

return ShineStreet
