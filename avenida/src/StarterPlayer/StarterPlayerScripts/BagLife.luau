--[[
	BagLife (ModuleScript em StarterPlayer > StarterPlayerScripts): o malote nas costas vivo, só na tela de cada jogador (Task 108).
	O servidor diz o que a pessoa leva: põe o modelo MaloteBack no corpo dela, preso por uma junta parada (BagJoint), com o peso e o alcance em
	atributos (Carry.attachBack). Cada tela, para todo mundo que está à vista:
	  • balança o saco (ou o item) na mola do Shared/BagRules: correr, virar, parar de repente, pular e cair;
	  • faz o corpo sentir o peso: o BodyAnim pergunta a pose do clipe "Carry" aqui (BodyAnim.Live), com a mão de verdade na corda;
	  • põe a corda por cima do ombro (e as duas do item), treme as notas da boca do saco, dá a ajeitada no ombro de tempos em tempos e solta uma
	    nota aqui e ali nas corridas longas;
	  • acende o fogo da mão quente na boca do saco (HotBag, o atributo Hot do personagem).
	Só mexe no Transform de junta: não decide posição, velocidade, valor nem entrega. Longe (Config.BodyAnim.Far, e FarLow nos gráficos baixos) ou
	escondido, tudo volta ao lugar de descanso e não custa nada. "Menos movimento": a pose fica, sem balanço. Boneco antigo (R6): o saco balança
	igual e o corpo usa o clipe desenhado. Sem este módulo, o malote fica parado no lugar certo.
	  • BagLife.Start()
	  • BagLife.Step(dt)        um quadro: quem chama é o PreSimulation (a conferência ao vivo, sem física, chama daqui)
	  • BagLife.Of(character)   o que está vivo nesse boneco (para a conferência)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BagRules = require(Shared:WaitForChild("BagRules"))
local Config = require(Shared:WaitForChild("Config"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local HotBag = require(script.Parent:WaitForChild("HotBag"))

local BagLife = {}

type Carrier = {
	character: Model,
	model: Model,
	root: BasePart,
	joint: Motor6D?, -- nil enquanto as peças ainda chegam
	notes: Motor6D?,
	cords: { BasePart },
	seat: any,
	swing: any,
	links: any,
	hips: { any }, -- as duas juntas do quadril: { direita, esquerda }
	awake: boolean,
	motion: { Air: boolean, Stride: number, Still: boolean },
	turns: { [string]: CFrame },
	share: { [string]: number },
	added: { [string]: CFrame },
	posed: boolean,
	lastY: number?,
	phase: number, -- a passada feita pela distância, quando as pernas não dizem nada
	legs: number, -- o quanto as pernas têm mexido
	ran: number, -- há quanto tempo corre sem parar
	hitch: number,
	kicked: boolean,
	nextHitch: number,
	nextNote: number,
	seed: number,
	fire: any, -- HotBag
}
type Note = { model: Model, from: CFrame, start: number, seed: number, by: Carrier }

local ROPE = { 170, 116, 52 } -- a mesma cor da corda do saco (Rope_AA7434)
local THICK = 0.2
local STEEP = 12 -- subindo ou caindo mais depressa que isto (studs/s) a pessoa está no ar
local RUN = 8 -- daqui para cima é corrida
local STRIDE = 1.25 -- a abertura das pernas (radianos) de uma passada cheia
local NOTES = { Most = 12, Each = 3, Near = 70, Side = 0.85 } -- as notas no ar: no jogo todo, por pessoa, até onde se vê e o tamanho
local ARMS = { "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow", "LeftWrist" }

local localPlayer = Players.LocalPlayer
local carriers: { [Model]: Carrier } = {}
local flying: { Note } = {}
local spare: { Model } = {}
local connection: RBXScriptConnection? = nil
local warned = false
local clock = 0 -- o relógio daqui: a soma dos quadros
local rng = Random.new()

local function flag(name: string): boolean
	return localPlayer ~= nil and localPlayer:GetAttribute(name) == true
end

local function mix(a: number, b: number, w: number): number
	return a + (b - a) * w
end

---------------------------------------------------------------------
-- A corda por cima do ombro
---------------------------------------------------------------------

-- uma peça presa em `to`; at = o lugar dela visto dali. Fica dentro do modelo do malote: some, apaga e é copiada junto com ele
local function piece(c: Carrier, to: BasePart, at: CFrame, size: Vector3, shape: Enum.PartType)
	local part = FX.Block(c.model, size, ROPE, shape)
	part.Name = "Corda"
	part.Massless = true
	part.Material = Enum.Material.Fabric
	part.CFrame = to.CFrame * at
	part.Anchored = false
	local weld = Instance.new("Weld")
	weld.Part0, weld.Part1, weld.C0 = to, part, at
	weld.Parent = part
	table.insert(c.cords, part)
end

local function strand(c: Carrier, to: BasePart, a: Vector3, b: Vector3, thick: number)
	local d = b - a
	if d.Magnitude < 0.02 then
		return
	end
	local x = d.Unit
	local up = if math.abs(x.Y) < 0.9 then Vector3.yAxis else Vector3.zAxis
	local z = x:Cross(up).Unit
	piece(c, to, CFrame.fromMatrix((a + b) / 2, x, z:Cross(x), z), Vector3.new(d.Magnitude, thick, thick), Enum.PartType.Cylinder)
end

local function knot(c: Carrier, to: BasePart, at: Vector3, size: number)
	piece(c, to, CFrame.new(at), Vector3.one * size, Enum.PartType.Ball)
end

local function rope(c: Carrier, torso: BasePart, body: BasePart, low: boolean)
	local seat = c.seat
	local thick = THICK * seat.Tall
	local item = seat.Kind == "Item"
	local toBody = (c.joint :: Motor6D).C1 -- o quadro da junta visto do corpo do saco: o que vem daqui vai junto com ele
	for _, side in if item then { 1, -1 } else { 1 } do
		local p = BagRules.Cord(seat, side)
		local way = (p[2] - p[1]).Unit
		local tail = p[1] - way * BagRules.Tail * seat.Tall -- a ponta que sobra embaixo da mão
		strand(c, torso, tail, p[2], thick)
		strand(c, torso, p[2], p[3], thick)
		if item then
			-- da quina de trás até o meio do item, entre ele e as costas, onde ela está amarrada: serve para item de qualquer formato
			local top, tie = BagRules.Tie(seat, side)
			strand(c, body, toBody * top, toBody * tie, thick)
			knot(c, body, toBody * tie, thick * 1.7)
		else
			strand(c, body, toBody.Position, toBody * Vector3.new(0, -0.3 * seat.Size, 0), thick)
		end
		if not low then
			knot(c, torso, p[2], thick * 1.02)
			knot(c, torso, p[3], thick * 1.02)
			knot(c, torso, tail, thick * 1.6)
		end
	end
end

---------------------------------------------------------------------
-- Quem leva
---------------------------------------------------------------------

local function put(c: Carrier, on: boolean)
	if c.awake == on then
		return
	end
	c.awake = on
	if not on then
		BagRules.Rest(c.swing)
		c.posed, c.ran, c.lastY = false, 0, nil
		if c.joint then
			c.joint.Transform = CFrame.identity
		end
		if c.notes then
			c.notes.Transform = CFrame.identity
		end
	end
end

local function hidden(character: Model): boolean
	return character:GetAttribute("Hidden") == true
end

local function veil(c: Carrier)
	local off = hidden(c.character)
	for _, part in c.cords do
		part.Transparency = if off then 1 else 0
	end
end

-- as peças chegaram? Lê o lugar que o servidor pôs na junta e o encaixe dos braços
local function ready(c: Carrier): boolean
	if c.joint then
		return true
	end
	local joint = c.model:FindFirstChild("BagJoint", true)
	if not (joint and joint:IsA("Motor6D")) then
		return false
	end
	local torso, body = joint.Part0, joint.Part1
	if not (torso and body and c.model:GetAttribute("Reach")) then
		return false
	end
	c.joint = joint
	local notes = c.model:FindFirstChild("BagNotes", true)
	c.notes = if notes and notes:IsA("Motor6D") then notes else nil
	c.seat = BagRules.Read(torso.Size, c.model:GetAttribute("Load"), c.model:GetAttribute("Weight"), c.model:GetAttribute("Reach"), joint.C0)
	c.links = BodyAnim.Links(c.character, ARMS) -- nil no boneco antigo (R6): vale o clipe desenhado
	for i, name in { "RightHip", "LeftHip" } do
		for _, d in c.character:GetDescendants() do
			if (d.Name == name or d.Name == (if i == 1 then "Right Hip" else "Left Hip")) and (d:IsA("Motor6D") or d:IsA("AnimationConstraint")) then
				c.hips[i] = d
				break
			end
		end
	end
	rope(c, torso, body, flag("LowGfx"))
	local step = tonumber(c.character:GetAttribute("Hot"))
	if step and step >= 1 then
		local ok, fire, parts = pcall(HotBag.Light, c.model, body, joint.C1, c.seat, step, flag("LowGfx"))
		if ok then
			c.fire = fire
			for _, part in parts :: any do
				table.insert(c.cords, part) -- some junto com a corda quando a pessoa se esconde (veil)
			end
		else
			warn("[BagLife] o fogo falhou:", fire)
		end
	end
	veil(c)
	return true
end

local function pitchOf(joint: any): number
	local x = joint.Transform:ToEulerAnglesXYZ()
	return x
end

-- a passada, de -1 a 1: a diferença das duas pernas. Sem pernas para ler (ninguém mexe nelas), a distância andada faz a conta
local function strideOf(c: Carrier, pace: number, dt: number): number
	local character = c.character
	if character:GetAttribute("Skate") == true or character:GetAttribute("Zipline") == true then
		return 0
	end
	local hips = c.hips
	local open = 0
	if hips[1] and hips[2] then
		open = (pitchOf(hips[1]) - pitchOf(hips[2])) / STRIDE
		if hips[1].Name == "Right Hip" then -- no R6 a junta é virada de lado: as pernas são lidas pela distância
			open = 0
		end
	end
	c.legs = math.max(math.abs(open), c.legs - dt * 0.8)
	c.phase += math.min(pace, 26) * dt * 0.62
	if c.legs < 0.12 then
		return math.sin(c.phase) * math.min(1, pace / 12)
	end
	return math.clamp(open, -1, 1)
end

---------------------------------------------------------------------
-- As notas que escapam
---------------------------------------------------------------------

local function newNote(): Model
	local ready_ = table.remove(spare)
	if ready_ then
		return ready_
	end
	local model = FX.Prop("NotaChao")
	if not model then
		local made = Instance.new("Model")
		made.Name, model = "NotaChao", made
		FX.Block(made, Vector3.new(1, 0.55, 0.07), { 92, 196, 86 })
		FX.Block(made, Vector3.new(0.8, 0.36, 0.09), { 190, 236, 170 })
		made.WorldPivot = CFrame.identity
	end
	local built = model :: Model
	local size = built:GetExtentsSize()
	built:ScaleTo(built:GetScale() * NOTES.Side / math.max(size.X, size.Y, size.Z, 0.05))
	return built
end

local function park(i: number)
	local note = flying[i]
	flying[i] = flying[#flying]
	flying[#flying] = nil
	note.model.Parent = nil
	table.insert(spare, note.model)
end

local function fly()
	for i = #flying, 1, -1 do
		local note = flying[i]
		local t = clock - note.start
		if t >= BagRules.NoteLife then
			park(i)
		else
			local at, turn, fade = BagRules.Note(note.seed, t)
			note.model:PivotTo(note.from * CFrame.new(at) * turn)
			if fade > 0 then
				for _, d in note.model:GetDescendants() do
					if d:IsA("BasePart") then
						d.LocalTransparencyModifier = fade
					end
				end
			end
		end
	end
end

local function letGo(c: Carrier)
	local mine = 0
	for _, note in flying do
		if note.by == c then
			mine += 1
		end
	end
	local mouth = c.notes and c.notes.Part1
	if #flying >= NOTES.Most or mine >= NOTES.Each or not mouth then
		return
	end
	local model = newNote()
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.LocalTransparencyModifier = 0
		end
	end
	local look = c.root.CFrame.LookVector
	local note: Note = {
		model = model,
		from = CFrame.new(mouth.Position + Vector3.new(0, 0.2, 0)) * CFrame.Angles(0, math.atan2(-look.X, -look.Z), 0),
		start = clock,
		seed = rng:NextInteger(1, 9999),
		by = c,
	}
	model:PivotTo(note.from)
	model.Parent = FX.Folder()
	table.insert(flying, note)
end

---------------------------------------------------------------------
-- O quadro
---------------------------------------------------------------------

local function angles(v: { number }): CFrame
	return CFrame.Angles(v[1], v[2], v[3])
end

local function stepOne(c: Carrier, dt: number, eye: Vector3?, far: number, still: boolean, low: boolean)
	local character, root = c.character, c.root
	local away = if eye then (root.Position - eye).Magnitude else 0
	if away > far or hidden(character) or not ready(c) then
		put(c, false)
		return
	end
	put(c, true)
	local seat, swing, motion = c.seat, c.swing, c.motion
	local y = root.Position.Y
	motion.Air = c.lastY ~= nil and dt > 0 and math.abs(y - c.lastY) / dt > STEEP
	c.lastY = y
	motion.Still = still
	motion.Stride = if still then 0 else strideOf(c, swing.pace, dt)
	BagRules.Step(swing, seat, root.CFrame, dt, motion)
	local pace = swing.pace

	-- a ajeitada no ombro: parado, de tempos em tempos; correndo, só quem leva peso
	if clock >= c.nextHitch then
		if c.nextHitch > 0 and not still and swing.air < 0.1 and (pace < 1.5 or seat.Weight > 0.45) then
			c.hitch, c.kicked = clock, false
		end
		c.nextHitch = clock + mix(8.5, 5, seat.Weight) + rng:NextNumber() * 3
	end
	local since = clock - c.hitch
	local sink, up = BagRules.Hitch(since)
	if not c.kicked and since >= BagRules.HitchAt then
		c.kicked = true
		swing.v += Vector3.new(0, BagRules.HitchKick[seat.Kind] * seat.Reach, 0)
	end
	sink *= 1 - math.min(1, pace / 6) -- correndo, o joelho não para para isso

	local transform, tug = BagRules.Transform(seat, swing);
	(c.joint :: Motor6D).Transform = transform
	if c.notes then
		local o = BagRules.Offset(seat, swing)
		local blow = math.min(1, pace / 16) * 0.1
		c.notes.Transform = CFrame.Angles(
			math.clamp(-0.45 * o.Z, -0.35, 0.35) + blow * math.sin(clock * 19 + c.seed),
			blow * math.sin(clock * 13 + c.seed * 2),
			math.clamp(0.45 * o.X, -0.35, 0.35) + blow * math.sin(clock * 23 + c.seed * 3)
		)
	end

	if c.fire then
		HotBag.Step(c.fire, clock, pace, still)
	end

	-- o corpo: quem escreve nas juntas é o BodyAnim, com a entrada e a saída suaves dele
	if c.links then
		local look = BagRules.Body(seat, swing, motion.Stride, sink * 0.13)
		BagRules.Arms(c.links, seat, look, tug + up * 0.09, c.turns, c.share)
		c.turns.Waist, c.turns.Neck = angles(look.Waist), angles(look.Neck)
		local bend, back = CFrame.Angles(look.Hip, 0, 0), CFrame.Angles(-2 * look.Hip, 0, 0)
		local added = c.added
		added.Root = CFrame.new(0, -look.Sink * seat.Tall, 0)
		added.RightHip, added.LeftHip = bend, bend
		added.RightKnee, added.LeftKnee = back, back
		added.RightAnkle, added.LeftAnkle = bend, bend
		c.posed = true
	end

	-- as notas, só de perto e só do saco
	c.ran = if pace > RUN then c.ran + dt else math.max(0, c.ran - 3 * dt)
	if seat.Kind == "Sack" and not still and not low and away < NOTES.Near and c.ran > BagRules.NoteEvery[1] and clock >= c.nextNote then
		c.nextNote = clock + mix(BagRules.NoteEvery[2], BagRules.NoteEvery[3], seat.Weight) * (0.75 + 0.5 * rng:NextNumber())
		letGo(c)
	end
end

local function forget(character: Model)
	local c = carriers[character]
	if c then
		carriers[character] = nil
		put(c, false)
	end
end

function BagLife.Step(dt: number)
	clock += dt
	local camera = Workspace.CurrentCamera
	local eye = camera and camera.CFrame.Position
	local low, still = flag("LowGfx"), flag("LessMotion")
	local far = if low then Config.BodyAnim.FarLow else Config.BodyAnim.Far
	for character, c in carriers do
		if c.model.Parent ~= character or not c.root.Parent then
			forget(character)
			continue
		end
		local ok, err = pcall(stepOne, c, dt, eye, far, still, low)
		if not ok then
			forget(character) -- fica parado no lugar de descanso, com o clipe desenhado
			if not warned then
				warned = true
				warn("[BagLife]", err)
			end
		end
	end
	if #flying > 0 then
		fly()
	end
	if next(carriers) == nil and #flying == 0 and connection then
		connection:Disconnect()
		connection = nil
	end
end

function BagLife.Of(character: Model): any
	return carriers[character], flying
end

-- a pose que o BodyAnim põe no lugar do desenho do clipe "Carry": os giros por junta, o peso de cada um e o que soma no que já tocava
local function pose(character: Model): ({ [string]: CFrame }?, { [string]: number }?, { [string]: CFrame }?)
	local c = carriers[character]
	if not c or not c.posed then
		return nil, nil, nil
	end
	return c.turns, c.share, c.added
end

local function take(character: Model, model: Instance)
	local root = character:FindFirstChild("HumanoidRootPart")
	if model.Name ~= "MaloteBack" or not model:IsA("Model") or not (root and root:IsA("BasePart")) then
		return
	end
	forget(character)
	carriers[character] = {
		character = character,
		model = model,
		root = root,
		joint = nil,
		notes = nil,
		cords = {},
		seat = nil,
		swing = BagRules.New(),
		links = nil,
		hips = {},
		awake = true,
		motion = { Air = false, Stride = 0, Still = false },
		turns = {},
		share = {},
		added = {},
		posed = false,
		lastY = nil,
		phase = 0,
		legs = 0,
		ran = 0,
		hitch = -9,
		kicked = true,
		nextHitch = clock + 2.5 + rng:NextNumber() * 3,
		nextNote = 0,
		seed = rng:NextNumber() * 9,
		fire = nil,
	}
	if not connection then
		connection = RunService.PreSimulation:Connect(BagLife.Step)
	end
end

local function watchCharacter(character: Model): () -> ()
	local connections = {
		character.ChildAdded:Connect(function(child)
			if child.Name == "MaloteBack" then
				take(character, child)
			end
		end),
		character:GetAttributeChangedSignal("Hidden"):Connect(function()
			local c = carriers[character]
			if c then
				veil(c)
			end
		end),
	}
	local now = character:FindFirstChild("MaloteBack")
	if now then
		take(character, now)
	end
	return function()
		for _, c in connections do
			c:Disconnect()
		end
		forget(character)
	end
end

local started = false

function BagLife.Start()
	if started then
		return
	end
	started = true
	BodyAnim.Live.Carry = pose
	local unwatch: { [Player]: () -> () } = {}
	local function clear(player: Player)
		local stop = unwatch[player]
		if stop then
			unwatch[player] = nil
			stop()
		end
	end
	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function(character: Model)
			clear(player)
			unwatch[player] = watchCharacter(character)
		end)
		player.CharacterRemoving:Connect(function()
			clear(player)
		end)
		if player.Character then
			clear(player)
			unwatch[player] = watchCharacter(player.Character)
		end
	end
	Players.PlayerAdded:Connect(onPlayer)
	Players.PlayerRemoving:Connect(clear)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayer, player)
	end
end

return BagLife
