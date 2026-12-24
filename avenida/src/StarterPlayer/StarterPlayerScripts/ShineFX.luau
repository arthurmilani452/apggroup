--[[
	ShineFX (ModuleScript em StarterPlayer > StarterPlayerScripts): veste os itens dourados e arco-íris (Config.Loot.Shine), só na tela de cada um.
	O servidor põe a etiqueta Shine (CollectionService) e o atributo Shine ("Ouro" ou "ArcoIris") no LootItem da vitrine e no modelo que vai nas
	costas ou cai no chão (Game/Loot, Game/Carry). Aqui as peças do PRÓPRIO modelo mudam:
	  • Ouro: cada peça vai para a cor do ouro no mesmo claro/escuro dela, espelhando o céu, e de tempos em tempos um brilho sobe pelo item;
	  • ArcoIris: as cores passam pelas peças, de baixo para cima, sem parar;
	  • os dois soltam brilhinhos e acendem uma luz (a da vitrine muda de cor; nas costas e no chão, uma própria).
	  ShineFX.Start()
	  ShineFX.Band(gui, shine)                        a faixa de cores do acabamento numa peça de tela (o cartão da entrega)
	  ShineFX.Dress(model, shine, plain?): () -> ()   veste outro modelo qualquer (a cópia da cena do roubo, o boneco do telhado) e devolve como
	                                                  tirar (ou basta destruir o modelo); plain = só as cores, sem luz nem brilhinhos
	Pego, ausente ou escondido (a pessoa na lixeira ou no bueiro), a luz e os brilhinhos apagam: não entregam onde ela está. O acabamento acabou
	(a rodada virou), as peças voltam exatamente às cores de antes. Gráficos leves: sem brilhinhos e sem luz própria, e as cores andam na metade
	das vezes. Menos movimento: sem o brilho que sobe, e o arco-íris quase parado. Longe da câmera nada roda. As contas: Shared/ShineRules.
]]

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local ShineRules = require(Shared:WaitForChild("ShineRules"))

local ShineFX = {}

local L = Config.Loot.Shine.Look
local TAG = "Shine"
local SKIP = { Anchor = true, ItemLight = true, Pivot = true, Hitbox = true, Corda = true } -- as peças fantasmas do item e a corda que o prende nas costas (BagLife)
local SWEEP = { Every = 2.6, Time = 0.7, Wide = 0.45, Power = 0.75 } -- o brilho que sobe pelo ouro

local player = Players.LocalPlayer

type Piece = { part: BasePart, color: Color3, material: Enum.Material, mirror: number, light: number, high: number, gold: Color3 }
type Dress = {
	model: Model, shine: string, plain: boolean, pieces: { Piece }, seen: { [BasePart]: boolean }, conns: { RBXScriptConnection }, offset: number,
	tinted: { [Light]: { any } }, lamp: PointLight?, glints: ParticleEmitter?, pending: boolean, over: boolean, swept: boolean,
}

local dressed: { [Model]: Dress } = {} -- os da etiqueta
local all: { [Dress]: boolean } = {} -- eles e os do Dress
local loop: RBXScriptConnection? = nil
local clock, serial = 0, 0

local function lowGfx(): boolean
	return player:GetAttribute("LowGfx") == true
end

local function calm(): boolean
	return player:GetAttribute("LessMotion") == true
end

local function glow(shine: string, now: number): Color3
	return Color3.new(ShineRules.Glow(shine, now))
end

---------------------------------------------------------------------
-- As peças
---------------------------------------------------------------------

-- o item está à mostra? (na vitrine e não pego; nas costas de quem não está escondido)
local function shown(dress: Dress): boolean
	local model = dress.model
	if model:GetAttribute("Taken") == true or model:GetAttribute("Absent") == true then
		return false
	end
	local holder = model.Parent
	return not (holder and holder:GetAttribute("Hidden") == true)
end

local function paint(dress: Dress, now: number)
	local gold = dress.shine == "Ouro"
	local sweep = if gold and not calm() then ((now + dress.offset) % SWEEP.Every) / SWEEP.Time * (1 + 2 * SWEEP.Wide) - SWEEP.Wide else 9
	if gold and sweep > 1 + SWEEP.Wide then
		if dress.swept then
			return -- o brilho já passou: nada muda até o próximo
		end
		dress.swept = true
	else
		dress.swept = false
	end
	for _, piece in dress.pieces do
		if gold then
			local k = math.clamp(1 - math.abs(piece.high - sweep) / SWEEP.Wide, 0, 1)
			piece.part.Color = piece.gold:Lerp(Color3.new(1, 1, 0.9), k * k * SWEEP.Power)
		else
			piece.part.Color = Color3.fromHSV(ShineRules.Rainbow(piece.high, piece.light, now + dress.offset, if calm() then L.Calm else nil))
		end
	end
end

-- acha as peças de agora (o modelo do Blender pode chegar depois), veste as novas e põe a luz e os brilhinhos na maior
local function settle(dress: Dress)
	dress.pending = false
	if dress.over then
		return
	end
	local model = dress.model
	local at = model:GetPivot()
	local pieces: { Piece }, low, high = {}, math.huge, -math.huge
	local big: BasePart?, size = nil, 0
	for _, piece in dress.pieces do
		if piece.part:IsDescendantOf(model) then
			table.insert(pieces, piece)
		end
	end
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and not SKIP[d.Name] and not dress.seen[d] then
			dress.seen[d] = true
			local light = ShineRules.Light(d.Color.R, d.Color.G, d.Color.B)
			table.insert(pieces, {
				part = d, color = d.Color, material = d.Material, mirror = d.Reflectance, light = light, high = 0, gold = Color3.new(ShineRules.Gold(light)),
			})
			if d.Material ~= Enum.Material.Neon and d.Material ~= Enum.Material.Glass then
				d.Material = Enum.Material.SmoothPlastic
			end
			d.Reflectance = L.Mirror[dress.shine]
		end
	end
	for _, piece in pieces do
		local y = at:PointToObjectSpace(piece.part.Position).Y
		piece.high = y
		low, high = math.min(low, y), math.max(high, y)
		local volume = piece.part.Size.Magnitude
		if volume > size then
			big, size = piece.part, volume
		end
	end
	for _, piece in pieces do
		piece.high = if high > low then (piece.high - low) / (high - low) else 0.5
	end
	dress.pieces, dress.swept = pieces, false
	paint(dress, os.clock())
	if dress.plain then
		return
	end
	-- a luz que o item já tem (a da vitrine) muda de cor e fica mais forte; sem nenhuma, uma própria na peça maior
	for _, d in model:GetDescendants() do
		if d:IsA("PointLight") and d ~= dress.lamp and not dress.tinted[d] then
			dress.tinted[d] = { d.Color, d.Range, d.Brightness }
			d.Color, d.Range, d.Brightness = glow(dress.shine, os.clock()), math.max(d.Range, L.Light.Range), math.max(d.Brightness, L.Light.Brightness)
		end
	end
	local fancy = not lowGfx()
	if next(dress.tinted) == nil and big and fancy and not (dress.lamp and dress.lamp:IsDescendantOf(model)) then
		-- do lado de fora, atrás de quem carrega: uma luz dentro da peça não acende o lado de fora dela
		local spot = Instance.new("Attachment")
		spot.Name = "ShineSpot"
		spot.Parent = big
		spot.WorldCFrame = at * CFrame.new(0, size * 0.35, size * 0.5 + 1)
		local lamp = Instance.new("PointLight")
		lamp.Name = "ShineLight"
		lamp.Color, lamp.Range, lamp.Brightness, lamp.Shadows = glow(dress.shine, os.clock()), L.Light.Range, L.Light.Own, false
		lamp.Parent = spot
		dress.lamp = lamp
	end
	if big and fancy and not (dress.glints and dress.glints:IsDescendantOf(model)) then
		local e = Instance.new("ParticleEmitter")
		local k = math.clamp(size * 0.2, 0.3, 2.4)
		e.Name = "ShineGlints"
		e.Texture = "rbxasset://textures/particles/sparkles_main.dds"
		e.Rate = L.Glints
		e.Lifetime = NumberRange.new(0.5, 0.9)
		e.Speed = NumberRange.new(0.2 * k, 0.9 * k)
		e.SpreadAngle = Vector2.new(180, 180)
		e.Rotation = NumberRange.new(-30, 30)
		e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.35, k), NumberSequenceKeypoint.new(1, 0) })
		e.Transparency = NumberSequence.new(0)
		e.LightEmission = 1
		e.LightInfluence = 0
		e.Color = ColorSequence.new(Color3.new(1, 1, 1), glow(dress.shine, os.clock()))
		e.Parent = big
		dress.glints = e
	end
end

local function later(dress: Dress)
	if not dress.pending then
		dress.pending = true
		task.defer(settle, dress)
	end
end

---------------------------------------------------------------------
-- Vestir e tirar
---------------------------------------------------------------------

local function light(dress: Dress)
	local on = shown(dress)
	if dress.lamp then
		dress.lamp.Enabled = on
	end
	if dress.glints then
		dress.glints.Enabled = on
		if not on then
			dress.glints:Clear()
		end
	end
end

local function step(dt: number)
	clock += dt
	if clock < (if lowGfx() then 2 else 1) / L.Fps then
		return
	end
	clock = 0
	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	local now = os.clock()
	for dress in all do
		local first = dress.pieces[1]
		if not first or not dress.model.Parent or (first.part.Position - eye).Magnitude > L.Near + first.part.Size.Magnitude * 8 or not shown(dress) then
			continue
		end
		paint(dress, now)
		if dress.shine == "ArcoIris" then
			local color = glow(dress.shine, now + dress.offset)
			for lamp in dress.tinted do
				lamp.Color = color
			end
			if dress.lamp then
				dress.lamp.Color = color
			end
			if dress.glints then
				dress.glints.Color = ColorSequence.new(Color3.new(1, 1, 1), color)
			end
		end
	end
end

local function open(model: Model, shine: string, plain: boolean): Dress
	serial += 1
	local dress: Dress = {
		model = model, shine = shine, plain = plain, pieces = {}, seen = {}, conns = {}, offset = serial * 0.37, tinted = {}, lamp = nil, glints = nil,
		pending = false, over = false, swept = false,
	}
	all[dress] = true
	settle(dress)
	light(dress)
	table.insert(dress.conns, model.DescendantAdded:Connect(function(d)
		if d:IsA("BasePart") and not SKIP[d.Name] then
			later(dress)
		end
	end))
	for _, name in { "Taken", "Absent" } do
		table.insert(dress.conns, model:GetAttributeChangedSignal(name):Connect(function()
			light(dress)
		end))
	end
	local holder = model.Parent
	if holder and holder:FindFirstChildOfClass("Humanoid") then
		table.insert(dress.conns, holder:GetAttributeChangedSignal("Hidden"):Connect(function()
			light(dress)
		end))
	end
	if not loop then
		loop = RunService.Heartbeat:Connect(step)
	end
	return dress
end

local function close(dress: Dress)
	if dress.over then
		return
	end
	dress.over = true
	all[dress] = nil
	for _, conn in dress.conns do
		conn:Disconnect()
	end
	for _, piece in dress.pieces do
		piece.part.Color, piece.part.Material, piece.part.Reflectance = piece.color, piece.material, piece.mirror
	end
	for lamp, was in dress.tinted do
		lamp.Color, lamp.Range, lamp.Brightness = was[1], was[2], was[3]
	end
	for _, extra in { dress.lamp and dress.lamp.Parent, dress.glints } :: { Instance? } do
		if extra then
			extra:Destroy()
		end
	end
	if next(all) == nil and loop then
		loop:Disconnect()
		loop = nil
	end
end

function ShineFX.Dress(model: Model, shine: any, plain: boolean?): () -> ()
	local kind = ShineRules.Of(shine)
	if not kind then
		return function() end
	end
	local dress = open(model, kind, plain == true)
	table.insert(dress.conns, model.Destroying:Connect(function()
		close(dress)
	end))
	return function()
		close(dress)
	end
end

-- a faixa de cores do acabamento numa peça de tela (a etiqueta do cartão da entrega); no arco-íris as cores andam, sem o "menos movimento"
function ShineFX.Band(target: GuiObject, shine: any)
	local kind = ShineRules.Of(shine)
	if not kind then
		return
	end
	local gradient = Instance.new("UIGradient")
	local function colors(now: number): ColorSequence
		if kind == "Ouro" then
			return ColorSequence.new({
				ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 214, 74)), ColorSequenceKeypoint.new(0.42, Color3.fromRGB(255, 190, 36)),
				ColorSequenceKeypoint.new(0.5, Color3.fromRGB(255, 250, 212)), ColorSequenceKeypoint.new(0.58, Color3.fromRGB(255, 196, 44)),
				ColorSequenceKeypoint.new(1, Color3.fromRGB(246, 150, 20)),
			})
		end
		local keys = {}
		for i = 0, 6 do
			table.insert(keys, ColorSequenceKeypoint.new(i / 6, Color3.fromHSV((i / 6 * 0.86 + now * L.Turn) % 1, 0.5, 1)))
		end
		return ColorSequence.new(keys)
	end
	gradient.Rotation = 14
	gradient.Color = colors(0)
	gradient.Parent = target
	if kind == "ArcoIris" and not calm() then
		task.spawn(function()
			while target:IsDescendantOf(game) do
				gradient.Color = colors(os.clock())
				task.wait(1 / L.Fps)
			end
		end)
	end
end

-- o item da etiqueta: veste, troca (ouro -> arco-íris) ou tira
local function follow(model: Instance)
	if not model:IsA("Model") then
		return
	end
	local shine = if CollectionService:HasTag(model, TAG) and model:IsDescendantOf(Workspace) then ShineRules.Of(model:GetAttribute("Shine")) else nil
	local old = dressed[model]
	if old and old.shine == shine then
		return
	end
	if old then
		close(old)
		dressed[model] = nil
	end
	if shine then
		dressed[model] = open(model, shine, false)
	end
end

function ShineFX.Start()
	local watched: { [Instance]: boolean } = setmetatable({}, { __mode = "k" }) :: any
	local function added(model: Instance)
		if not watched[model] then
			watched[model] = true
			model:GetAttributeChangedSignal("Shine"):Connect(function()
				follow(model)
			end)
		end
		follow(model)
	end
	CollectionService:GetInstanceAddedSignal(TAG):Connect(added)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(follow)
	for _, model in CollectionService:GetTagged(TAG) do
		added(model)
	end
end

return ShineFX
