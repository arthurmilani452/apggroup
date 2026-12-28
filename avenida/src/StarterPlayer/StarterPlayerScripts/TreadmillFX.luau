--[[
	TreadmillFX (ModuleScript em StarterPlayer > StarterPlayerScripts): a esteira de cada base viva na tela, de todos os jogadores.
	Puro enfeite: nada aqui colide, vende ou mexe em nível. As contas são do Shared/TreadmillLook, os números do Config.FX.Treadmill.
	  • as luzes dos trilhos: uma acende a cada nível (atributo Level do modelo Treadmill), na cor da esteira do nível;
	  • as setas da lona: rolam para trás na velocidade do dono enquanto ele corre (atributo Running); paradas quando não;
	  • as peças do modelo que se mexem, pelo começo do nome: Gira (o enfeite do alto), Sobe (sobe e desce), PiscaA e PiscaB (alternam)
	    e Fogo (só aparece correndo); correndo, tudo mais rápido;
	  • as esteiras refeitas (EsteiraNova<n>) e as do guardião (EsteiraGuarda<n>) têm o jeito delas no Config.FX.Treadmill.New e .Guard: cada peça
	    gira, balança, pula, pisca o olho ou pulsa por conta própria, e em volta voam as partículas e as peças soltas (gota, bolha, nota, porca).
	    O efeito do dono em ReplicatedStorage/VFX, se existir, entra no lugar destes e fica ligado enquanto alguém corre;
	  • faíscas saindo da ponta da lona, mais nas esteiras mais altas;
	  • em cima de cada uma, o nome e quanto ela treina por passo (Tag); brilhos no corpo, mais nas mais altas;
	  • a festa no lugar quando o nível sobe (anel e estrelinhas), maior quando chega uma esteira nova.
	Só as esteiras a até Far studs da câmera têm isso (LowFar nos gráficos leves, sem faíscas). "Menos movimento": nada gira nem pisca.
	  TreadmillFX.Start()
	  TreadmillFX.Rolling(model, speed?)   a tela do próprio corredor manda na lona dele sem esperar o servidor (nil devolve ao servidor)
	  TreadmillFX.FrameOf(belt)            o frame da esteira (o da âncora, no chão) pela lona: os mini-jogos (TreadmillGames) usam o mesmo
]]

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local TreadmillLook = require(Shared:WaitForChild("TreadmillLook"))
local TreadmillRules = require(Shared:WaitForChild("TreadmillRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local TreadmillFX = {}

local S = Config.FX.Treadmill
local BELT = Config.PlotLook.Treadmill.Belt
local Locale = require(Shared:WaitForChild("Locale"))
local MOVES = { "Gira", "Sobe", "PiscaA", "PiscaB", "Fogo" }

type Mover = { part: BasePart, kind: string, rel: CFrame, alpha: number, phase: number, row: any?, at: CFrame?, axis: Vector3? } -- sem at: só aparece e some
type Puff = { emitter: ParticleEmitter, calm: number, run: number }
type Loose = { part: BasePart, row: any, n: number, alpha: number, turn: CFrame }
type View = {
	model: Model,
	frame: CFrame,
	folder: Folder,
	lamps: { { part: BasePart, n: number } },
	arrows: { BasePart }, -- dois braços por seta
	movers: { Mover },
	spark: ParticleEmitter,
	glint: ParticleEmitter, -- os brilhos no corpo da frente
	shine: Part,
	tag: BillboardGui,
	tier: number,
	level: number,
	stage: number,
	skin: Instance?,
	shift: number,
	turn: number,
	speed: number, -- o quanto a lona rola agora (studs/s)
	beat: number, -- o relógio das peças: anda mais rápido com alguém correndo
	live: number, -- 0 parada, 1 correndo, passando macio de um para o outro
	kick: number, -- subiu de nível: ainda se agita por estes segundos
	extra: Folder?, -- as partículas e as peças soltas desta esteira (ou o efeito do dono)
	puffs: { Puff },
	loose: { Loose },
	owner: { any }, -- os emissores do efeito do dono: ligados enquanto alguém corre
	low: boolean, -- feita com os gráficos baixos: se a pessoa troca nos Ajustes, é feita de novo
}

local views: { [Model]: View } = {}
local forced: { [Model]: number } = {}
local started = false
local player = Players.LocalPlayer

local function color(rgb: { number }): Color3
	return Color3.fromRGB(rgb[1], rgb[2], rgb[3])
end

local function lowGfx(): boolean
	return player ~= nil and player:GetAttribute("LowGfx") == true
end

local function deco(parent: Instance, name: string, size: Vector3, tone: Color3): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.CastShadow = false
	p.Material = Enum.Material.Neon
	p.Size = size
	p.Color = tone
	p.Parent = parent
	return p
end

-- o frame da esteira (o da âncora, no chão), pela lona
local function frameOf(belt: BasePart): CFrame
	return belt.CFrame * CFrame.new(-(BELT.X0 + BELT.X1) / 2, belt.Size.Y / 2 - BELT.Top, 0)
end
TreadmillFX.FrameOf = frameOf

-- o modelo que entrou de verdade ("" = a base em blocos): o nome e as cores são os dele
local function skinOf(view: View): string
	return view.model:GetAttribute("Skin") or ""
end

local function tones(view: View): { Color: { number }, Belt: { number } }
	return TreadmillLook.Tones(view.stage, nil, skinOf(view))
end

local function paint(view: View)
	local row = tones(view)
	local on, belt = color(row.Color), color(row.Belt)
	local lit = TreadmillLook.Lit(view.level)
	for _, lamp in view.lamps do
		local shining = lamp.n <= lit
		lamp.part.Color = if shining then on else color(S.LampOff)
		lamp.part.Material = if shining then Enum.Material.Neon else Enum.Material.SmoothPlastic
	end
	for _, arm in view.arrows do
		arm.Color = belt
	end
	view.spark.Color = ColorSequence.new(on, belt)
	view.glint.Color = ColorSequence.new(Color3.new(1, 1, 1), on)
end

-- o nome da esteira e o que ela treina por passo, em cima dela
local function writeTag(view: View)
	local name, step = view.tag:FindFirstChild("Name_"), view.tag:FindFirstChild("Step")
	if name and name:IsA("TextLabel") and step and step:IsA("TextLabel") then
		name.Text = Locale.T(TreadmillLook.NameKey(view.stage, nil, skinOf(view)))
		name.TextColor3 = color(tones(view).Color)
		step.Text = Locale.T("TREAD_STEP", { n = TreadmillLook.StepPoints(TreadmillRules.Rate(view.tier)) })
	end
end

local function placeArrows(view: View)
	local parts, frames = {}, {}
	for i, arrow in TreadmillLook.Arrows(view.shift) do
		for k, side in { -1, 1 } do
			local arm = view.arrows[(i - 1) * 2 + k]
			-- o bico para o painel (-X): cada braço abre para trás
			local tip = CFrame.new(arrow.x, BELT.Top + 0.04, 0) * CFrame.Angles(0, -side * math.rad(S.ArrowAngle), 0)
			table.insert(parts, arm)
			table.insert(frames, view.frame * tip * CFrame.new(S.ArrowSize[1] / 2 - 0.08, 0, 0))
			arm.Transparency = arrow.alpha
		end
	end
	workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
end

-- as partículas e as peças soltas da esteira refeita, ou o efeito do dono (VFX/<Effect>) no lugar delas. Gráficos baixos: nada disso
local function dress(view: View, row: any?)
	if view.extra then
		view.extra:Destroy()
		view.extra = nil
	end
	view.puffs, view.loose, view.owner = {}, {}, {}
	if not row or lowGfx() then
		return
	end
	local extra = Instance.new("Folder")
	extra.Name = "Extra"
	extra.Parent = view.folder
	view.extra = extra
	local vfx = ReplicatedStorage:FindFirstChild("VFX")
	local tpl = vfx and vfx:FindFirstChild(row.Effect)
	if tpl and (tpl:IsA("Model") or tpl:IsA("BasePart")) then
		local clone = tpl:Clone() :: any
		clone:PivotTo(view.frame)
		local all = clone:GetDescendants()
		table.insert(all, clone)
		for _, d in all do
			if d:IsA("BasePart") then
				d.Anchored, d.CanCollide, d.CanTouch, d.CanQuery = true, false, false, false
			elseif d:IsA("ParticleEmitter") or d:IsA("Trail") or d:IsA("Beam") then
				d.Enabled = false
				table.insert(view.owner, d)
			end
		end
		clone.Parent = extra
		return
	end
	for _, puff in row.Puffs do
		local kind, at = S.Kinds[puff[1]], puff[2]
		local spot = deco(extra, "Puff", Vector3.one * 0.3, Color3.new(1, 1, 1))
		spot.Transparency = 1
		spot.CFrame = view.frame * CFrame.new(at[1], at[2], at[3])
		local e = Instance.new("ParticleEmitter")
		e.Texture = kind.Texture
		e.Rate = 0
		e.Lifetime = NumberRange.new(kind.Life[1], kind.Life[2])
		e.Speed = NumberRange.new(kind.Speed[1], kind.Speed[2])
		e.SpreadAngle = Vector2.new(kind.Spread, kind.Spread)
		e.Size = NumberSequence.new(kind.Size[1], kind.Size[2])
		e.Transparency = NumberSequence.new(kind.Alpha, 1)
		e.Color = ColorSequence.new(color(kind.Color))
		e.LightEmission = kind.Glow
		e.Acceleration = Vector3.new(0, kind.Rise, 0)
		e.Rotation = NumberRange.new(0, 360)
		e.Parent = spot
		table.insert(view.puffs, { emitter = e, calm = puff[3], run = puff[4] })
	end
	for _, piece in row.Loose do
		-- uma peça do próprio modelo (a nota de música), cada uma de uma cor, ou uma bolinha
		local from = {}
		if piece.Piece then
			for _, mover in view.movers do
				if mover.kind == piece.Piece then
					table.insert(from, mover.part)
				end
			end
		end
		for n = 1, piece.N do
			local model = from[(n - 1) % math.max(1, #from) + 1]
			local part: BasePart
			if model then
				part = model:Clone()
				part.Size = model.Size * piece.Scale
				part.Parent = extra
			else
				local ball = deco(extra, "Loose", Vector3.one * piece.Size, color(piece.Color))
				ball.Shape = Enum.PartType.Ball
				ball.Material = Enum.Material.SmoothPlastic
				part = ball
			end
			part.Transparency = 1
			table.insert(view.loose, { part = part, row = piece, n = n, alpha = piece.Alpha, turn = if model then view.frame.Rotation:ToObjectSpace(model.CFrame.Rotation) else CFrame.identity })
		end
	end
end

-- as peças que se mexem do modelo de agora (a esteira troca de modelo quando chega a próxima)
local function findMovers(view: View)
	local skin: Instance? = nil
	for _, child in view.model:GetChildren() do
		if child:GetAttribute("Stage") ~= nil then
			skin = child
		end
	end
	if skin == view.skin then
		return
	end
	view.skin = skin
	table.clear(view.movers)
	-- a esteira é a do modelo que está lá (o nível pode chegar à tela um instante depois dele)
	local name, stage: any = nil, view.stage
	if skin then
		name, stage = skin:GetAttribute("Model3D"), tonumber(skin:GetAttribute("Stage")) or view.stage
	end
	local life = TreadmillLook.Life(name, stage)
	local top = Config.PlotLook.Treadmill.Console.Top
	for _, part in if skin then skin:GetDescendants() else {} do
		if part:IsA("BasePart") then
			top = math.max(top, view.frame:PointToObjectSpace(part.Position).Y + part.Size.Y / 2)
			local label = string.match(part.Name, "^(%a+)_") or ""
			local row = if life then life.Movers[label] else nil
			if row or table.find(MOVES, label) then
				table.insert(view.movers, {
					part = part, kind = label, rel = view.frame:ToObjectSpace(part.CFrame), alpha = part.Transparency, phase = #view.movers, row = row,
					at = if row and row.At then CFrame.new(row.At[1], row.At[2], row.At[3]) else nil, axis = if row and row.Axis then Vector3.new(row.Axis[1], row.Axis[2], row.Axis[3]) else nil,
				})
			end
		end
	end
	dress(view, life)
	-- os brilhos ficam no corpo (não no ar entre as asas e a galhada das mais altas); a placa vai por cima de tudo
	local body, tall = TreadmillLook.Bodies(name, stage)[1], math.min(top, S.Move.GlintTop)
	view.shine.Size = Vector3.new(body[2] - body[1] + 1, tall - 1, body[4] * 2 + 0.6)
	view.shine.CFrame = view.frame * CFrame.new((body[1] + body[2]) / 2, tall / 2 + 0.5, 0)
	view.tag.StudsOffsetWorldSpace = Vector3.new(0, top - tall / 2 - 0.5 + S.Tag.Up, 0)
	paint(view) -- o nome e as cores são os do modelo que acabou de entrar
	writeTag(view)
end

local function moveParts(view: View, now: number, still: boolean)
	local running = view.speed > 0
	local pace = if running then S.Move.Fast else 1
	local parts, frames = {}, {}
	for _, mover in view.movers do
		local kind = mover.kind
		if not mover.part.Parent then
			continue
		end
		if kind == "Fogo" then
			mover.part.Transparency = if not running then 1 elseif still then mover.alpha else 0.12 + 0.18 * (1 + math.sin(now * S.Move.Flame + mover.phase * 2))
		elseif kind == "PiscaA" or kind == "PiscaB" then
			local on = still or (math.floor(now * S.Move.Blink * pace) % 2 == 0) == (kind == "PiscaA")
			mover.part.Transparency = if on then mover.alpha else S.Move.BlinkAlpha
			mover.part.Material = if on then Enum.Material.Neon else Enum.Material.SmoothPlastic
		elseif mover.row then -- a esteira refeita e a do guardião: o jeito de cada peça (Config.FX.Treadmill.New e .Guard)
			local row, at, axis = mover.row, mover.at, mover.axis
			local angle, slide, gone = 0, 0, if row.Blink then 1 else 0 -- parada, o olho fica aberto
			if not still then
				angle, slide, gone = TreadmillLook.Pose(row, view.beat, view.live)
			end
			if row.Flicker or row.Blink or row.Pulse then
				mover.part.Transparency = if row.Blink then gone else mover.alpha + (1 - mover.alpha) * gone -- a pálpebra vem escondida do servidor
			end
			if at and axis then
				table.insert(parts, mover.part)
				table.insert(frames, view.frame * CFrame.new(axis * slide) * at * CFrame.fromAxisAngle(axis, angle) * at:Inverse() * mover.rel)
			end
		elseif not still then
			local local_ = mover.rel
			if kind == "Gira" then
				local axis = CFrame.new(S.Move.Axis[view.stage] or 0, 0, 0)
				local_ = axis * CFrame.Angles(0, view.turn, 0) * axis:Inverse() * local_
			else
				local_ = CFrame.new(0, S.Move.Bob * (0.5 + 0.5 * math.sin(view.turn * S.Move.BobRate)), 0) * local_
			end
			table.insert(parts, mover.part)
			table.insert(frames, view.frame * local_)
		end
	end
	-- as peças soltas: as da vez (Calm) sempre, as outras só com alguém correndo
	for _, piece in view.loose do
		local x, y, z, gone = TreadmillLook.Loose(piece.row, piece.n, now)
		local there = if still then 0 elseif piece.n <= piece.row.Calm then 1 else view.live
		piece.part.Transparency = 1 - (1 - piece.alpha) * (1 - gone) * there
		if there > 0.01 then
			table.insert(parts, piece.part)
			table.insert(frames, view.frame * CFrame.new(x, y, z) * piece.turn)
		end
	end
	if #parts > 0 then
		workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

-- com alguém correndo a esteira refeita solta mais partículas, e o efeito do dono liga
local function flow(view: View)
	local running, quiet = view.speed > 0, lowGfx() or UI.lessMotion()
	for _, puff in view.puffs do
		puff.emitter.Rate = if quiet then 0 elseif running then puff.run else puff.calm
	end
	for _, d in view.owner do
		d.Enabled = running and not quiet
	end
end

local function ring(at: Vector3, tone: Color3, size: number, time: number)
	local p = deco(FX.Folder(), "TreadmillRing", Vector3.new(0.25, 1, 1), tone)
	p.Shape = Enum.PartType.Cylinder
	p.CFrame = CFrame.new(at) * CFrame.Angles(0, 0, math.pi / 2)
	p.Transparency = 0.25
	TweenService:Create(p, TweenInfo.new(time, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Size = Vector3.new(0.1, size, size), Transparency = 1 }):Play()
	Debris:AddItem(p, time + 0.1)
end

-- a festa no lugar: o nível subiu; new = chegou uma esteira nova
local function celebrate(view: View, new: boolean)
	local row = tones(view)
	local middle = view.frame * CFrame.new((BELT.X0 + BELT.X1) / 2, BELT.Top + 0.2, 0)
	local at, P = middle.Position, S.Party
	view.kick = P.Kick * (if new then P.New else 1)
	-- o efeito do dono (VFX/EsteiraNivel e VFX/EsteiraTroca), se existir, entra no lugar do nosso
	local made = if new then FX.Template("EsteiraTroca", middle) else FX.Template("EsteiraNivel", middle)
	if made then
		return
	end
	view.spark:Emit(if lowGfx() then 8 elseif new then S.NewBurst else S.Burst)
	if UI.lessMotion() then
		return
	end
	ring(at, color(row.Color), S.Ring.Size, S.Ring.Time)
	if new then
		task.delay(0.18, ring, at, color(row.Belt), S.Ring.Size * 1.5, S.Ring.Time * 1.3)
	end
	-- dos dois lados da lona sobe um punhado nas cores da esteira, e a poeira abre no chão
	for k, tone in { row.Color, row.Belt } do
		local side = if k == 1 then 1 else -1
		local star = table.clone(P.Star)
		star.Color = tone
		FX.Puff(middle * CFrame.new(-1, 0, side * BELT.Half) * CFrame.lookAt(Vector3.zero, Vector3.new(0, 1, side * 0.35), Vector3.xAxis), star, if new then P.New else 1)
	end
	FX.Puff(view.frame * CFrame.new(0, 0.4, 0), P.Dust, if new then P.New else 1)
end

local function build(model: Model, belt: BasePart): View
	local folder = Instance.new("Folder")
	folder.Name = "TreadmillView"
	local frame = frameOf(belt)
	local level = tonumber(model:GetAttribute("Level")) or 0
	local lamps, arrows = {}, {}
	for _, lamp in TreadmillLook.Lamps() do
		local bulb = deco(folder, "Lamp", Vector3.new(S.LampSize[1], S.LampSize[2], S.LampSize[3]), color(S.LampOff))
		local round = Instance.new("SpecialMesh")
		round.MeshType = Enum.MeshType.Sphere
		round.Parent = bulb
		bulb.CFrame = frame * CFrame.new(lamp.x, lamp.y, lamp.z)
		table.insert(lamps, { part = bulb :: BasePart, n = lamp.n })
	end
	for _ = 1, S.Arrows * 2 do
		table.insert(arrows, deco(folder, "Arrow", Vector3.new(S.ArrowSize[1], S.ArrowSize[2], S.ArrowSize[3]), Color3.new(1, 1, 1)) :: BasePart)
	end
	local mouth = deco(folder, "Mouth", Vector3.new(0.4, 0.4, BELT.Half * 1.6), Color3.new(1, 1, 1))
	mouth.Transparency = 1
	mouth.CFrame = frame * CFrame.new(BELT.X1, BELT.Top + 0.1, 0) * CFrame.Angles(0, 0, -math.pi / 2)
	local spark = Instance.new("ParticleEmitter")
	spark.Rate = 0
	spark.Lifetime = NumberRange.new(0.35, 0.7)
	spark.Speed = NumberRange.new(5, 11)
	spark.SpreadAngle = Vector2.new(35, 35)
	spark.Acceleration = Vector3.new(0, 8, 0)
	spark.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.5), NumberSequenceKeypoint.new(1, 0) })
	spark.LightEmission = 1
	spark.Parent = mouth
	-- os brilhos em volta do corpo da frente e a placa flutuante (o tamanho e a altura vêm do modelo: findMovers)
	local shine = deco(folder, "Shine", Vector3.one, Color3.new(1, 1, 1))
	shine.Transparency = 1
	shine.CFrame = frame
	local glint = Instance.new("ParticleEmitter")
	glint.Rate = 0
	glint.Lifetime = NumberRange.new(0.5, 1)
	glint.Speed = NumberRange.new(0)
	glint.Shape = Enum.ParticleEmitterShape.Box
	glint.ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface
	glint.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.4, 1.1), NumberSequenceKeypoint.new(1, 0) })
	glint.LightEmission = 1
	glint.ZOffset = 1
	glint.Parent = shine
	local tag = Instance.new("BillboardGui")
	tag.Name = "TreadmillTag"
	tag.Size = UDim2.fromOffset(S.Tag.W, S.Tag.H)
	tag.LightInfluence = 0
	tag.MaxDistance = S.Tag.Far
	tag.Adornee = shine
	for i, name in { "Name_", "Step" } do
		UI.label({
			Name = name, Position = UDim2.fromScale(0, (i - 1) * 0.5), Size = UDim2.fromScale(1, if i == 1 then 0.46 else 0.5), Text = "", TextColor3 = if i == 1 then UI.Colors.White else UI.Colors.Gain, StrokeThickness = 3, Parent = tag,
		})
	end
	tag.Parent = shine
	folder.Parent = FX.Folder()
	local view: View = {
		model = model, frame = frame, folder = folder, lamps = lamps, arrows = arrows, movers = {}, spark = spark, glint = glint, shine = shine, tag = tag, tier = tonumber(model:GetAttribute("Tier")) or 1,
		level = level, stage = TreadmillLook.Stage(level), skin = nil, shift = 0, turn = 0, speed = 0, beat = 0, live = 0, kick = 0, extra = nil, puffs = {}, loose = {}, owner = {}, low = lowGfx(),
	}
	paint(view)
	writeTag(view)
	placeArrows(view)
	return view
end

local function drop(model: Model)
	local view = views[model]
	if view then
		views[model] = nil
		for _, mover in view.movers do -- as peças voltam ao lugar do desenho: a próxima volta não mede do meio de um movimento
			if mover.part.Parent then
				mover.part.CFrame = view.frame * mover.rel
				mover.part.Transparency = mover.alpha
				if mover.kind == "PiscaA" or mover.kind == "PiscaB" then
					mover.part.Material = Enum.Material.Neon
				end
			end
		end
		view.folder:Destroy()
	end
end

-- de tempo em tempo: quem está perto ganha as luzes, quem ficou longe perde; o nível e a esteira de agora
local function scan()
	local plots = workspace:FindFirstChild("Plots")
	local camera = workspace.CurrentCamera
	if not (plots and camera) then
		return
	end
	local eye, far = camera.CFrame.Position, if lowGfx() then S.LowFar else S.Far
	local keep: { [Model]: boolean } = {}
	for _, plot in plots:GetChildren() do
		local built = plot:FindFirstChild("Built")
		local model = built and built:FindFirstChild("Treadmill")
		local belt = model and model:FindFirstChild("Belt")
		if model and model:IsA("Model") and belt and belt:IsA("BasePart") and (belt.Position - eye).Magnitude <= far then
			keep[model] = true
			if views[model] and views[model].low ~= lowGfx() then
				drop(model)
			end
			local view = views[model]
			if not view then
				view = build(model, belt)
				views[model] = view
			end
			findMovers(view)
			local level = tonumber(model:GetAttribute("Level")) or 0
			if level ~= view.level then
				local up, before = level > view.level, view.stage
				view.level, view.stage = level, TreadmillLook.Stage(level)
				paint(view)
				writeTag(view)
				if up then
					celebrate(view, view.stage ~= before)
				end
			end
			local tier = tonumber(model:GetAttribute("Tier")) or 1
			if tier ~= view.tier then
				view.tier = tier
				writeTag(view)
			end
			view.tag.Enabled = model:GetAttribute("Game") == nil and not forced[model] -- num mini-jogo é o placar; e quem está correndo já tem o nome e o nível na barra
			view.glint.Rate = if lowGfx() or UI.lessMotion() then 0 else (view.stage - 1) * S.Move.Glint
			local speed = forced[model] or (if model:GetAttribute("Running") == true then TreadmillRules.Speed(level) else 0)
			view.speed = speed
			local top = if speed > 0 and not lowGfx() and not UI.lessMotion() then 1 else 0
			view.spark.Rate = top * (S.SparkRate[1] + (S.SparkRate[2] - S.SparkRate[1]) * (view.stage - 1) / (#Config.Treadmill.Stages - 1))
			flow(view)
		end
	end
	for model in views do
		if not keep[model] then
			drop(model)
		end
	end
	for model in forced do
		if not model.Parent then
			forced[model] = nil
		end
	end
end

function TreadmillFX.Rolling(model: Model, speed: number?)
	forced[model] = speed
	local view = views[model]
	if view then
		view.speed = speed or 0
	end
end

function TreadmillFX.Start()
	if started then
		return
	end
	started = true
	RunService.PreRender:Connect(function(dt: number)
		local now, still = os.clock(), UI.lessMotion()
		for _, view in views do
			if view.speed > 0 then
				view.shift += TreadmillLook.Roll(view.speed) * dt
				placeArrows(view)
			end
			view.turn += dt * S.Move.Spin * (if view.speed > 0 then S.Move.Fast else 1)
			-- as refeitas: o relógio acelera macio, e na hora de subir de nível a esteira inteira se agita
			view.kick = math.max(0, view.kick - dt)
			view.live += ((if view.speed > 0 or view.kick > 0 then 1 else 0) - view.live) * math.min(1, dt * 5)
			view.beat += dt * (1 + (S.Move.Fast - 1) * view.live)
			moveParts(view, now, still)
		end
	end)
	while true do
		local ok, err = pcall(scan)
		if not ok then
			warn("[TreadmillFX]", err)
		end
		task.wait(S.Scan)
	end
end

return TreadmillFX
