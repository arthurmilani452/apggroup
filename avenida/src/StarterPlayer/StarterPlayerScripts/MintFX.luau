--[[
	MintFX (ModuleScript em StarterPlayer > StarterPlayerScripts): a máquina de dinheiro de cada base (Built.Mint) viva na tela.
	Puro enfeite: a renda cai no cofre pelo servidor (Economy); nada aqui paga, vende ou colide. As contas são do Shared/MintLook, os números do
	Config.FX.Mint e os pontos de cada modelo do Config.PlotLook.Mint.
	  • as notas: a Nota do modelo vai saindo pela boca; pronta, voa dando cambalhota até o monte, descansa e some. Mais rápido a cada nível;
	  • as peças do modelo que se mexem, pelo começo do nome: Gira, Sobe (sobe e desce), PiscaA e PiscaB (alternam);
	  • em cima, o nome e quanto rende por segundo; brilhos no corpo, mais nos níveis altos;
	  • a máquina nova (nível ou visual) chega crescendo, com anel e estrelinhas quando o nível subiu;
	  • na própria base: o "+$" em cima do monte, a placa de melhorar (BaseSign) e, com o cofre cheio, a máquina para e avisa.
	Só as máquinas a até Far studs da câmera (LowFar nos gráficos leves, com uma nota só). "Menos movimento": nada voa, gira nem pisca.
	Com a casa por dentro (Config.Home.On) ela fica no salão, em cima do terreno, no tamanho do atributo Scale: só existe na tela de quem está
	naquele salão (HomeIn, ou o HomeInside mostrando ele numa cena); para os outros o modelo sai do mundo desta tela, e nada dela roda. As placas
	e os brilhos de lá são menores (S.Home).
	  MintFX.Start()
	  MintFX.Update(snapshot)   o State (preço da placa, cofre cheio)
	  MintFX.Skin(terreno)      o modelo da máquina dessa base, mesmo guardado (o BaseUp faz a cópia dele)
	  MintFX.Hold(terreno) / MintFX.Free(terreno)   o BaseUp está fazendo a festa dela
]]

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local MintLook = require(Shared:WaitForChild("MintLook"))
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))
local BaseSign = require(script.Parent:WaitForChild("BaseSign"))
local FX = require(script.Parent:WaitForChild("FX"))
local HomeInside = require(script.Parent:WaitForChild("HomeInside"))
local MintPanel = require(script.Parent:WaitForChild("MintPanel"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MintFX = {}

local S = Config.FX.Mint
local STAGES = Config.PlotLook.Mint.Stages
local L = if Config.Home.On then S.Home else S -- as placas, os brilhos e o anel no tamanho do lugar dela
local MOVES = { "Gira", "Sobe", "PiscaA", "PiscaB" }
local C = UI.Colors
local player = Players.LocalPlayer

type Mover = { part: BasePart, kind: string, rel: CFrame, alpha: number }
type Bill = { parts: { BasePart }, born: number?, yaw: number, dx: number, dz: number, landed: boolean }
type View = {
	model: Model, frame: CFrame, folder: Folder, plot: Instance, mine: boolean,
	scale: number, -- quantas vezes o tamanho do desenho (os pontos do Config.PlotLook.Mint são os do desenho)
	level: number, stage: number, skin: Model,
	movers: { Mover },
	axis: CFrame, -- o eixo da peça Gira (o Y dele)
	note: { { part: BasePart, rel: CFrame, alpha: number } }, -- a Nota do modelo, no frame da nota
	mouth: CFrame, -- o frame da nota na boca, no frame da máquina
	bills: { Bill },
	since: number, -- quando saiu a última
	turn: number,
	grown: number?, -- quando começou a crescer (nil = já está do tamanho)
	shine: Part, glint: ParticleEmitter, spark: ParticleEmitter, tag: BillboardGui,
	pop: BillboardGui?, popAt: number,
}

local views: { [Model]: View } = {}
local seen: { [Instance]: { owner: any, level: number, stage: number } } = {} -- o que cada base mostrava da última vez: o nível subiu?
local parked: { [Model]: Model } = {} -- Built.Mint -> o modelo dela fora do mundo: está num salão que esta tela não mostra
local held: { [Instance]: string } = {} -- a base onde o BaseUp faz a festa: "wait" = nada desta máquina agora; "land" = ela já chegou caindo, não cresce
local snapshot: any = nil
local sign: any = nil -- a BaseSign da própria máquina, com o Model dela
local started = false
local random = Random.new()

local function color(rgb: { number }): Color3
	return Color3.fromRGB(rgb[1], rgb[2], rgb[3])
end

local function vector(v: { number }): Vector3
	return Vector3.new(v[1], v[2], v[3])
end

local function lowGfx(): boolean
	return player ~= nil and player:GetAttribute("LowGfx") == true
end

local function deco(parent: Instance, name: string, size: Vector3, tone: Color3): Part
	local p = Instance.new("Part")
	p.Name, p.Size, p.Color = name, size, tone
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = true, false, false, false, false
	p.Material = Enum.Material.Neon
	p.Parent = parent
	return p
end

-- o que a máquina deste nível rende; na do dono desta tela, com o bônus dele (Game/Bonus, no State)
local function income(level: number, mine: boolean): number
	local b = if mine and type(snapshot) == "table" then snapshot.Bonus else nil
	return Formulas.FarmIncome(level) * (if type(b) == "table" then tonumber(b.Farm) or 1 else 1)
end

local function vaultFull(): boolean
	return type(snapshot) == "table" and (snapshot.VaultCap or 0) > 0 and (snapshot.Vault or 0) >= snapshot.VaultCap
end

---------------------------------------------------------------------
-- O modelo de agora: as peças que se mexem e o molde da nota
---------------------------------------------------------------------

local function axisOf(row: any, scale: number): CFrame
	if not row.Spin then
		return CFrame.identity
	end
	local up = vector(row.Spin[2]).Unit
	local side = if math.abs(up.X) > 0.9 then Vector3.zAxis else Vector3.xAxis
	local right = up:Cross(side).Unit
	return CFrame.fromMatrix(vector(row.Spin[1]) * scale, right, up)
end

local function wear(view: View, skin: Model)
	local stage = tonumber(skin:GetAttribute("Stage")) or 1
	view.skin, view.stage = skin, stage
	local row = STAGES[stage]
	table.clear(view.movers)
	table.clear(view.note)
	for _, bill in view.bills do
		for _, part in bill.parts do
			part:Destroy()
		end
	end
	table.clear(view.bills)
	view.axis = axisOf(row, view.scale)
	local top, notes = 4 * view.scale, {}
	for _, part in skin:GetDescendants() do
		if not part:IsA("BasePart") then
			continue
		end
		local rel = view.frame:ToObjectSpace(part.CFrame)
		top = math.max(top, rel.Y + part.Size.Y / 2)
		if string.sub(part.Name, 1, 5) == "Nota_" then
			table.insert(notes, { part = part, rel = rel, alpha = part.Transparency })
		end
		local label = string.gsub(part.Name, "^Perto", "") -- PertoGira_: o miúdo que gira junto (o BaseNear o esconde de longe)
		for _, kind in MOVES do
			if string.sub(label, 1, #kind + 1) == kind .. "_" then
				table.insert(view.movers, { part = part, kind = kind, rel = rel, alpha = part.Transparency })
			end
		end
	end
	-- o frame da nota: no meio dela, inclinado como ela sai
	local mid = Vector3.zero
	for _, n in notes do
		mid += n.rel.Position / #notes
	end
	view.mouth = CFrame.new(mid) * CFrame.Angles(0, 0, math.atan2(row.Out[2], row.Out[1]))
	for _, n in notes do
		n.rel = view.mouth:ToObjectSpace(n.rel)
		table.insert(view.note, n)
	end
	for _ = 1, if #notes == 0 then 0 elseif lowGfx() then S.LowPool else S.Pool do
		local bill: Bill = { parts = {}, born = nil, yaw = 0, dx = 0, dz = 0, landed = false }
		for _, n in notes do
			local copy = n.part:Clone()
			copy.Name = "Bill"
			copy.CastShadow = false
			copy.Transparency = 1
			copy.Parent = view.folder
			table.insert(bill.parts, copy)
		end
		table.insert(view.bills, bill)
	end
	local body, scale = row.Bodies[1], view.scale
	view.shine.Size = Vector3.new((body[2] - body[1]) * scale + 1, math.max(2, top - 1), (body[4] - body[3]) * scale + 1)
	view.shine.CFrame = view.frame * CFrame.new((body[1] + body[2]) / 2 * scale, top / 2 + 0.3, (body[3] + body[4]) / 2 * scale)
	view.tag.StudsOffsetWorldSpace = Vector3.new(0, top / 2 - 0.3 + L.Tag.Up, 0)
	view.glint.Color = ColorSequence.new(Color3.new(1, 1, 1), color(row.Color))
	view.spark.Color = ColorSequence.new(color(row.Color), Color3.fromRGB(110, 255, 150))
end

local function writeTag(view: View)
	local name, rate = view.tag:FindFirstChild("Name_"), view.tag:FindFirstChild("Rate")
	if name and name:IsA("TextLabel") and rate and rate:IsA("TextLabel") then
		local full = view.mine and vaultFull()
		name.Text = Locale.T("MINT_NAME_" .. view.stage)
		name.TextColor3 = color(STAGES[view.stage].Color)
		rate.Text = if full then Locale.T("MINT_FULL") else Locale.T("MINT_RATE", { n = PanelKit.Money(income(view.level, view.mine)) })
		rate.TextColor3 = if full then C.Danger else C.Gain
	end
end

---------------------------------------------------------------------
-- A cada quadro
---------------------------------------------------------------------

local function hide(bill: Bill)
	bill.born = nil
	for _, part in bill.parts do
		part.Transparency = 1
	end
end

local function paintPop(view: View, now: number)
	local pop = view.pop
	if not pop then
		return
	end
	local t = (now - view.popAt) / L.Pop.Life
	pop.Enabled = t < 1
	if t >= 1 then
		return
	end
	pop.StudsOffsetWorldSpace = Vector3.new(0, 1.2 * view.scale + L.Pop.Rise * (1 - (1 - t) ^ 2), 0)
	local fade = math.clamp((t - 0.6) / 0.4, 0, 1)
	local label = pop:FindFirstChild("Text")
	if label and label:IsA("TextLabel") then
		label.TextTransparency = fade
		local stroke = label:FindFirstChildOfClass("UIStroke")
		if stroke then
			stroke.Transparency = fade
		end
	end
end

local function print_(view: View, now: number, parts: { BasePart }, frames: { CFrame })
	if #view.bills == 0 then
		return
	end
	local every = MintLook.Every(view.level)
	local stopped = view.mine and vaultFull()
	local row, scale = STAGES[view.stage], view.scale
	-- a nota do modelo vai saindo; pronta, uma cópia voa do mesmo lugar
	local ready = math.clamp((now - view.since) / every, 0, 1)
	if ready >= 1 and not stopped then
		for _, bill in view.bills do
			if not bill.born then
				bill.born, bill.landed = now, false
				bill.yaw = math.rad(random:NextNumber(-S.Yaw, S.Yaw))
				bill.dx, bill.dz = random:NextNumber(-S.Spread, S.Spread) / 2, random:NextNumber(-S.Spread, S.Spread)
				for i, part in bill.parts do
					part.Transparency = view.note[i].alpha
				end
				view.since, ready = now, 0
				break
			end
		end
	end
	local out = vector(row.Out).Unit
	local inside = CFrame.new(out * -1.1 * scale * (1 - ready)) * view.mouth
	for _, n in view.note do
		table.insert(parts, n.part)
		table.insert(frames, view.frame * inside * n.rel)
	end
	local sx, sy, sz = MintLook.Fly(view.stage, 0)
	local start = view.mouth.Position - Vector3.new(sx, sy, sz) * scale
	local tilt = math.atan2(row.Out[2], row.Out[1])
	for k, bill in view.bills do
		local born = bill.born
		if not born then
			continue
		end
		local u = (now - born) / S.Fly
		local x, y, z = MintLook.Fly(view.stage, u)
		local s = math.clamp(u, 0, 1)
		local shift = start * (1 - s) + Vector3.new(bill.dx, k * 0.03, bill.dz) * s * scale
		local at = CFrame.new(Vector3.new(x, y, z) * scale + shift) * CFrame.Angles(0, bill.yaw * s, 0) * CFrame.Angles(0, 0, tilt * (1 - s) - 2 * math.pi * S.Flips * s)
		for i, part in bill.parts do
			table.insert(parts, part)
			table.insert(frames, view.frame * at * view.note[i].rel)
		end
		if u >= 1 and not bill.landed then
			bill.landed = true
			view.popAt = now
		end
		local left = now - born - S.Fly - S.Rest
		if left > S.Fade then
			hide(bill)
		elseif left > 0 then
			for i, part in bill.parts do
				part.Transparency = view.note[i].alpha + (1 - view.note[i].alpha) * left / S.Fade
			end
		end
	end
end

-- a máquina nova chega crescendo, passa um pouco do tamanho e assenta
local function grow(view: View, now: number): boolean
	local from = view.grown
	if not from then
		return false
	end
	local t = (now - from) / S.Grow
	if t >= 1 then
		view.grown = nil
		view.skin:ScaleTo(view.scale)
		return false
	end
	local k = t - 1
	local back = 1 + 2.7 * k ^ 3 + 1.7 * k ^ 2
	view.skin:ScaleTo(view.scale * math.max(0.1, S.GrowFrom + (1 - S.GrowFrom) * back))
	return true
end

local function move(view: View, now: number, dt: number, still: boolean)
	if not view.skin.Parent or grow(view, now) then
		return
	end
	local parts, frames = {}, {}
	if not still then
		view.turn += dt * S.Spin
		print_(view, now, parts, frames)
	end
	for _, mover in view.movers do
		local kind = mover.kind
		if kind == "PiscaA" or kind == "PiscaB" then
			local on = still or (math.floor(now * S.Blink) % 2 == 0) == (kind == "PiscaA")
			mover.part.Transparency = if on then mover.alpha else S.BlinkAlpha
			mover.part.Material = if on then Enum.Material.Neon else Enum.Material.SmoothPlastic
		elseif not still then
			local rel = if kind == "Gira"
				then view.axis * CFrame.Angles(0, view.turn, 0) * view.axis:Inverse() * mover.rel
				else CFrame.new(0, S.Bob * view.scale * (0.5 + 0.5 * math.sin(now * S.BobRate)), 0) * mover.rel
			table.insert(parts, mover.part)
			table.insert(frames, view.frame * rel)
		end
	end
	if #parts > 0 then
		workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
	paintPop(view, now)
end

---------------------------------------------------------------------
-- A festa e a entrada de cada base
---------------------------------------------------------------------

local function celebrate(view: View)
	local at = (view.frame * CFrame.new(0, 0.4, 0)).Position
	view.spark:Emit(if lowGfx() then 12 else L.Burst)
	FX.Sound("LevelUp", at)
	if UI.lessMotion() then
		return
	end
	local p = deco(FX.Folder(), "MintRing", Vector3.new(0.25, 2, 2), color(STAGES[view.stage].Color))
	p.Shape = Enum.PartType.Cylinder
	p.CFrame = CFrame.new(at) * CFrame.Angles(0, 0, math.pi / 2)
	p.Transparency = 0.25
	TweenService:Create(p, TweenInfo.new(L.Ring.Time, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Size = Vector3.new(0.1, L.Ring.Size, L.Ring.Size), Transparency = 1 }):Play()
	Debris:AddItem(p, L.Ring.Time + 0.1)
end

local function emitter(parent: Instance, name: string): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Name = name
	e.Rate = 0
	e.LightEmission = 1
	e.Shape = Enum.ParticleEmitterShape.Box
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface
	e.Parent = parent
	return e
end

-- size.Studs = do tamanho das coisas do mundo (de longe encolhe junto); sem ele, W e H em pixels
local function billboard(name: string, size: any, to: Instance): BillboardGui
	local gui = Instance.new("BillboardGui")
	gui.Name = name
	gui.Size = if size.Studs then UDim2.fromScale(size.Studs[1], size.Studs[2]) else UDim2.fromOffset(size.W, size.H)
	gui.LightInfluence = 0
	gui.MaxDistance = size.Far
	gui.Adornee = to :: any
	gui.Parent = to
	return gui
end

local function build(model: Model, plot: Instance, anchor: BasePart, skin: Model): View
	local folder = Instance.new("Folder")
	folder.Name = "MintView"
	local shine = deco(folder, "Shine", Vector3.one, Color3.new(1, 1, 1))
	shine.Transparency = 1
	local glint = emitter(shine, "Glint")
	glint.Lifetime = NumberRange.new(0.5, 1)
	glint.Speed = NumberRange.new(0)
	glint.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.4, 1.2), NumberSequenceKeypoint.new(1, 0) })
	glint.ZOffset = 1
	local spark = emitter(shine, "Spark")
	spark.Lifetime = NumberRange.new(0.5, 1)
	spark.Speed = NumberRange.new(8, 18)
	spark.Acceleration = Vector3.new(0, -14, 0)
	spark.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.8), NumberSequenceKeypoint.new(1, 0) })
	local tag = billboard("MintTag", L.Tag, shine)
	for i, name in { "Name_", "Rate" } do
		UI.label({
			Name = name, Position = UDim2.fromScale(0, (i - 1) * 0.5), Size = UDim2.fromScale(1, if i == 1 then 0.46 else 0.5), Text = "", TextColor3 = if i == 1 then C.White else C.Gain, StrokeThickness = 3, Parent = tag,
		})
	end
	local mine = plot:GetAttribute("Owner") == player.UserId
	folder.Parent = FX.Folder()
	local view: View = {
		model = model, frame = anchor.CFrame, folder = folder, plot = plot, mine = mine, scale = tonumber(model:GetAttribute("Scale")) or 1, level = tonumber(model:GetAttribute("Level")) or 1, stage = 1, skin = skin, movers = {}, axis = CFrame.identity,
		note = {}, mouth = CFrame.identity, bills = {}, since = os.clock(), turn = 0, grown = nil, shine = shine, glint = glint, spark = spark, tag = tag, pop = nil, popAt = -math.huge,
	}
	wear(view, skin)
	if mine then
		local pile = STAGES[view.stage].Pile
		local spot = deco(folder, "PopSpot", Vector3.one * 0.2, Color3.new(1, 1, 1))
		spot.Transparency = 1
		spot.CFrame = view.frame * CFrame.new(Vector3.new(pile[1], S.PileTop, pile[2]) * view.scale)
		local pop = billboard("MintPop", L.Pop, spot)
		pop.Enabled = false
		UI.label({ Name = "Text", Size = UDim2.fromScale(1, 1), Text = "+" .. PanelKit.Money(income(view.level, true) * MintLook.Every(view.level)), TextColor3 = C.Gain, StrokeThickness = 3, Parent = pop })
		view.pop = pop
	end
	writeTag(view)
	return view
end

-- as peças voltam ao lugar do desenho: da próxima vez que a máquina entrar em cena, as contas não saem do meio de um movimento
local function rest(view: View)
	if not view.skin.Parent then
		return
	end
	if view.grown then
		view.grown = nil
		view.skin:ScaleTo(view.scale)
	end
	for _, mover in view.movers do
		mover.part.CFrame = view.frame * mover.rel
		mover.part.Transparency = mover.alpha
		if mover.kind == "PiscaA" or mover.kind == "PiscaB" then
			mover.part.Material = Enum.Material.Neon
		end
	end
	for _, n in view.note do
		n.part.CFrame = view.frame * view.mouth * n.rel
	end
end

local function drop(model: Model)
	local view = views[model]
	if view then
		views[model] = nil
		rest(view)
		view.folder:Destroy()
	end
end

---------------------------------------------------------------------
-- No salão: só existe para quem está nele
---------------------------------------------------------------------

local function skinIn(model: Instance): Model?
	for _, child in model:GetChildren() do
		if child:IsA("Model") and child:GetAttribute("Stage") ~= nil then
			return child
		end
	end
	return nil
end

-- as peças Perto que o BaseNear escondeu voltam: ele esquece o modelo que sai do mundo e, na volta, acha que elas estão aparecendo
local function plain(skin: Model)
	for _, part in skin:GetDescendants() do
		if part:IsA("BasePart") then
			part.LocalTransparencyModifier = 0
		end
	end
end

local function inView(plot: Instance): boolean
	local index = tonumber(plot:GetAttribute("Index"))
	return not Config.Home.On or (player:GetAttribute("HomeIn") == index and player:GetAttribute("HomeFloor") == nil) or (index ~= nil and HomeInside.Shown(index))
end

local function park(model: Model)
	local skin = skinIn(model)
	if skin then
		drop(model)
		plain(skin)
		skin.Parent = nil
		parked[model] = skin -- a que já estava guardada o servidor trocou por esta
	end
end

local function unpark(model: Model)
	local skin = parked[model]
	parked[model] = nil
	if skin and not skinIn(model) then
		plain(skin)
		skin.Parent = model
	end
end

function MintFX.Skin(plot: Instance): Model?
	local built = plot:FindFirstChild("Built")
	local model = built and built:FindFirstChild("Mint")
	return if model then skinIn(model) or parked[model :: Model] else nil
end

-- chegou uma base (ou a mesma, refeita na compra): o nível subiu? o visual mudou?
local function arrive(view: View)
	local owner = view.plot:GetAttribute("Owner")
	local before = seen[view.plot]
	seen[view.plot] = { owner = owner, level = view.level, stage = view.stage }
	if not before or before.owner ~= owner then
		return
	end
	local landed = held[view.plot] == "land"
	held[view.plot] = nil
	if before.stage ~= view.stage and not landed and not UI.lessMotion() then
		view.grown = os.clock()
	end
	if view.level > before.level then
		celebrate(view)
	end
end

---------------------------------------------------------------------
-- A placa da própria máquina
---------------------------------------------------------------------

local function dropSign()
	if sign then
		sign.Drop()
		sign = nil
	end
end

local function paintSign()
	if not sign then
		return
	end
	local level = if type(snapshot) == "table" then tonumber(snapshot.Farm) or 1 else tonumber(sign.Model:GetAttribute("Level")) or 1
	local up, price = LevelRules.Next(level) -- a máquina sobe com a base: a placa vende o próximo nível dela
	local now = PanelKit.Money(income(level, true))
	sign.Paint(
		if up then Locale.T("BASE_SIGN", { n = up }) else Locale.T("BASE_SIGN_MAX"),
		if up then Locale.T("MINT_SIGN_GAIN", { now = now, next = PanelKit.Money(income(up, true)) }) else Locale.T("MINT_RATE", { n = now }),
		if price then PanelKit.Money(price) else nil,
		price ~= nil and type(snapshot) == "table" and PurchaseRules.Validate(snapshot, "Level", nil) == true
	)
end

local function buildSign(model: Model, anchor: BasePart)
	dropSign()
	local P = L.Sign
	local made: any = BaseSign.New({
		Name = "MintSign", Size = P,
		Frame = anchor.CFrame * CFrame.new(P.X, 0, P.Z) * CFrame.Angles(0, math.rad(P.Turn + 180), 0),
		Buy = function(button: TextButton)
			PanelKit.Buy(button, "Level", nil, snapshot)
			paintSign()
		end,
		Look = function()
			MintPanel.Open(snapshot)
		end,
	})
	made.Model = model
	sign = made
	paintSign()
end

function MintFX.Update(data: any)
	snapshot = data
	paintSign()
	for _, view in views do
		if view.mine then
			writeTag(view)
			local label = view.pop and view.pop:FindFirstChild("Text")
			if label and label:IsA("TextLabel") then
				label.Text = "+" .. PanelKit.Money(income(view.level, true) * MintLook.Every(view.level))
			end
		end
	end
end

-- de tempo em tempo: quem está perto ganha vida, quem ficou longe perde; a máquina de agora
local function scan()
	local plots = workspace:FindFirstChild("Plots")
	local camera = workspace.CurrentCamera
	if not (plots and camera) then
		return
	end
	local eye, far = camera.CFrame.Position, if lowGfx() then S.LowFar else S.Far
	local keep: { [Model]: boolean } = {}
	local own = false
	for _, plot in plots:GetChildren() do
		local built = plot:FindFirstChild("Built")
		local model = built and built:FindFirstChild("Mint")
		local anchor = model and model:FindFirstChild("Anchor")
		if not (model and model:IsA("Model") and anchor and anchor:IsA("BasePart")) then
			continue
		end
		if not inView(plot) then
			park(model)
			continue
		end
		unpark(model)
		if plot:GetAttribute("Owner") == player.UserId then
			own = true
			if not sign or sign.Model ~= model or not sign.Folder.Parent then
				buildSign(model, anchor)
			end
		end
		if (anchor.Position - eye).Magnitude > far or held[plot] == "wait" then
			continue
		end
		local skin = skinIn(model)
		if not skin then
			continue
		end
		keep[model] = true
		local view = views[model]
		if not view then
			view = build(model, plot, anchor, skin)
			views[model] = view
			arrive(view)
		elseif view.skin ~= skin then
			wear(view, skin)
			writeTag(view)
			arrive(view)
		end
		view.glint.Rate = if lowGfx() or UI.lessMotion() then 0 else (view.stage - 1) * S.Glint
	end
	for model in views do
		if not keep[model] then
			drop(model)
		end
	end
	for model, skin in parked do -- a base foi refeita (ou esvaziou): a guardada não volta mais
		if not model:IsDescendantOf(workspace) then
			parked[model] = nil
			skin:Destroy()
		end
	end
	if not own then
		dropSign()
	end
end

local function look()
	local ok, err = pcall(scan)
	if not ok then
		warn("[MintFX]", err)
	end
end

-- o BaseUp vai derrubar a máquina nova do céu: até o Free, nada dela voa nem brilha nesta base
function MintFX.Hold(plot: Instance)
	held[plot] = "wait"
	for model, view in views do
		if view.plot == plot then
			drop(model)
		end
	end
end

function MintFX.Free(plot: Instance)
	if held[plot] == "wait" then
		held[plot] = "land"
	end
end

function MintFX.Start()
	if started then
		return
	end
	started = true
	RunService.PreRender:Connect(function(dt: number)
		local now, still = os.clock(), UI.lessMotion()
		for model, view in views do
			local ok, err = pcall(move, view, now, dt, still)
			if not ok then
				warn("[MintFX]", err)
				drop(model) -- a próxima volta monta de novo, sem repetir o erro a cada quadro
			end
		end
	end)
	if Config.Home.On then -- entrou, saiu ou a base foi refeita: na hora, sem esperar a próxima volta
		player:GetAttributeChangedSignal("HomeIn"):Connect(look)
		HomeInside.Changed:Connect(look)
		workspace:WaitForChild("Plots").DescendantAdded:Connect(function(d)
			if d:GetAttribute("Stage") ~= nil then
				task.defer(look)
			end
		end)
	end
	while true do
		look()
		task.wait(S.Scan)
	end
end

return MintFX
