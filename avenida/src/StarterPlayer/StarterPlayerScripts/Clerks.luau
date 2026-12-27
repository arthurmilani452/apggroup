--[[
	Clerks (ModuleScript em StarterPlayer > StarterPlayerScripts): o atendente de cada balcão, feito no Blender. Fica na mania dele, cumprimenta quem chega,
	leva um susto quando o assalto começa, se encolhe atrás do balcão, espia e levanta quando acaba. Só a tela de quem está perto o desenha; o servidor não sabe
	dele, e nada do roubo muda. As decisões são do Shared/CounterRules, os números do Config.Counter, as fichas do Config.ClerkLook e do Config.VendorLook, e o jeito
	de cada um dos módulos ClerkClips e VendorClips. Os corpos o servidor monta em ReplicatedStorage (PedestrianBodies: ClerkBodies e VendorBodies).
	  Clerks.Start()        liga (o ClientMain chama)
	  Clerks.Step(dt)       um quadro
	  Clerks.Head(loja)     a cabeça de quem atende nesta loja, se ele está à vista: o grito do alarme sai dele (Crowd); nil = loja sem atendente, ou ele não aparece agora
	  Clerks.Act(id, kind)  faz um clipe dele agora, uma vez (o presente do Noel), se ele está à vista -> em que segundo a coisa chega na mão da pessoa (Hand, na
	                        ficha), ou nil: ele não está aqui
	  Clerks.Lives          { [Id da loja] = quem atende }, à vista ou não (o Crowd e as conferências leem)
	O pedreiro do fim da avenida (Config.WorksLook, WorksClips, WorksBodies) é um deles sem loja: na ficha, Place = { x, y, z, para onde olha (graus) } em vez do Spot.
	O Ladrão Noel da praça (Config.NoelLook, NoelClips, NoelBodies) também: Twin = { pasta do Map, Model3D } é a estátua dele no mapa, e o lugar é o dela. A estátua
	continua lá (a colisão, o prompt e quem está longe ou nos gráficos leves); some só desta tela enquanto ele está vivo aqui.
	Na ficha: Kind = o Id da loja; Spot = { U, Back, Up }; Props = { { Label, Kind, From, To, Grow } } (a peça que só aparece nesse trecho do clipe; Grow = cresce até o
	tamanho dela); Beats = { { Kind, At, Sound, Volume, Speed } ou { Kind, At, Puff = "RightHand", Color } } (o som e a poeirinha de cada momento).
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local RivalRules = require(Shared:WaitForChild("RivalRules"))
local Rules = require(Shared:WaitForChild("CounterRules"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local ClipCook = require(script.Parent:WaitForChild("ClipCook"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local Pedestrians = require(script.Parent:WaitForChild("Pedestrians"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))

-- o jeito de cada turma só é lido se ela existe na ficha
local CREWS = {
	{ Look = "ClerkLook", Bodies = "ClerkBodies", Clips = function(): any
		return require(Shared:WaitForChild("ClerkClips"))
	end },
	{ Look = "VendorLook", Bodies = "VendorBodies", Clips = function(): any
		return require(Shared:WaitForChild("VendorClips"))
	end },
	{ Look = "WorksLook", Bodies = "WorksBodies", Clips = function(): any
		return require(Shared:WaitForChild("WorksClips"))
	end },
	{ Look = "NoelLook", Bodies = "NoelBodies", Clips = function(): any
		return require(Shared:WaitForChild("NoelClips"))
	end },
}
local KINDS = { "Idle", "Greet", "Give", "Scare", "Hide", "Peek", "Rise" } -- na ordem em que as contas são feitas; ninguém tem todos
local SHOPS = { "Shops", "SmallShops" }

local Clerks = {}

local C = Config.Counter
local BLINK = Config.PedestrianLook.Blink

type Prop = { Rows: { any }, Parts: { BasePart }, On: any? } -- a peça, os trechos em que ela aparece e em qual deles está agora
type Life = {
	Model: Model, Root: BasePart, Head: BasePart?, Stand: Model?, Twin: Instance?, Person: any, Look: any, Clips: any, Shop: Instance?, Register: Instance?, Items: Instance?,
	At: Vector3, Mind: any, Alarm: number, Think: number, Near: BasePart?, -- onde fica, o que decide, até quando o alarme o segura, quem está perto
	Kind: string?, Halt: (() -> ())?, Clock: { at: number }, Long: number, Loop: boolean, -- o clipe de agora e em que segundo ele está
	Props: { Prop }, Turn: Vector3, Wide: boolean?, Blink: number, Shown: boolean,
}

local lives: { [string]: Life } = {}
local byModel: { [Model]: Life } = {}
Clerks.Lives = lives
local folder: Folder? = nil
local started, warned = false, false

---------------------------------------------------------------------
-- O corpo
---------------------------------------------------------------------

local function long(life: Life, kind: string): number
	local clip = BodyClips.Get(life.Clips.Name(life.Person.Id, kind)) :: any
	return if clip then clip.Length else C.Time[kind] or 1
end

local function halt(life: Life)
	if life.Halt then
		life.Halt()
	end
	life.Kind, life.Halt = nil, nil
end

-- toca um clipe com o relógio na mão deste módulo: as peças e os sons saem na hora certa
local function play(life: Life, kind: string, from: number?): boolean
	local name = life.Clips.Name(life.Person.Id, kind)
	local clip = BodyClips.Get(name) :: any
	if not clip or clip.Make then
		return false -- as contas dele ainda estão na fila (ClipCook): continua no que estava fazendo, e o step tenta de novo
	end
	halt(life)
	local clock = { at = from or 0 }
	local stop = BodyAnim.Play(life.Model, name, clock)
	if stop then
		life.Kind, life.Halt, life.Clock, life.Long, life.Loop = kind, stop, clock, clip.Length, clip.Looped == true
	end
	return stop ~= nil
end

local function props(life: Life, t: number)
	for _, prop in life.Props do
		local on: any? = nil
		for _, row in prop.Rows do
			if life.Kind == row.Kind and t >= row.From and t < row.To then
				on = row
				break
			end
		end
		if on ~= prop.On then
			prop.On = on
			for _, part in prop.Parts do
				part.Transparency = if on then 0 else 1
				part.Size = part:GetAttribute("Full") :: Vector3
			end
		end
		if on and on.Grow then
			local k = 0.15 + 0.85 * math.clamp((t - on.From) / math.max(1e-3, on.To - on.From), 0, 1) ^ 0.6
			for _, part in prop.Parts do
				part.Size = (part:GetAttribute("Full") :: Vector3) * k
			end
		end
	end
end

local function beats(life: Life, before: number, t: number)
	for _, beat in life.Person.Beats or {} do
		if beat.Kind == life.Kind and ((beat.At > before and beat.At <= t) or (t < before and (beat.At > before or beat.At <= t))) then
			local limb = life.Model:FindFirstChild(beat.Puff or "Head")
			if limb and limb:IsA("BasePart") then
				if beat.Sound then
					FX.Sound(beat.Sound, limb.Position, beat.Volume or 0.25, beat.Speed or 1)
				end
				if beat.Puff then
					local puff = table.clone(C.Puff) :: any
					puff.Color = beat.Color or { 255, 250, 240 }
					FX.Puff(CFrame.new(limb.Position, limb.Position + Vector3.yAxis), puff)
				end
			end
		end
	end
end

---------------------------------------------------------------------
-- A cara
---------------------------------------------------------------------

BodyClips.Add({ ClerkGaze = { Length = 1, Looped = true, Priority = 4.5, In = 0.2, Out = 0.2, Keys = { { T = 0, Pose = {} }, { T = 1, Pose = {} } } } })

BodyAnim.Live.ClerkGaze = function(model: Model): ({ [string]: CFrame }?, { [string]: number }?, { [string]: CFrame }?)
	local life = byModel[model]
	return {}, nil, if life then { Neck = CFrame.Angles(life.Turn.X, life.Turn.Y, 0) } else nil
end

local function gaze(life: Life, dt: number)
	local G = C.Gaze
	local goal = Vector3.zero
	local near = life.Near
	if near and near.Parent and life.Head and (life.Kind == "Idle" or life.Kind == "Greet" or life.Kind == "Give") then
		local to = (life.Root.CFrame * CFrame.Angles(0, math.rad(life.Person.Face or 0), 0)):PointToObjectSpace(near.Position + Vector3.new(0, 1.5 - (life.Head.Position.Y - life.Root.Position.Y), 0))
		local flat = math.sqrt(to.X * to.X + to.Z * to.Z)
		if to.Z < 0 and flat > 1 then
			local turn, tilt = math.rad(G.Turn), math.rad(G.Tilt)
			goal = Vector3.new(math.clamp(math.atan2(to.Y, flat), -tilt, tilt), math.clamp(math.atan2(-to.X, -to.Z), -turn, turn), 0) * G.Share
		end
	end
	life.Turn = life.Turn:Lerp(goal, math.min(1, dt * G.Speed))
end

local function face(life: Life, now: number)
	local kind = life.Kind
	local wide = kind == "Scare" or kind == "Hide" or kind == "Peek"
	if wide ~= life.Wide then
		life.Wide = wide
		Pedestrians.Face(life.Model, wide, life.Look)
	end
	if now >= life.Blink then
		if life.Blink > 0 and not wide then
			Pedestrians.Eyes(life.Model, 0.12)
			task.delay(BLINK.Time, function()
				if not life.Wide then
					Pedestrians.Eyes(life.Model, 1)
				end
			end)
		end
		life.Blink = now + BLINK.Every[1] + (BLINK.Every[2] - BLINK.Every[1]) * math.random()
	end
end

---------------------------------------------------------------------
-- O que acontece na loja
---------------------------------------------------------------------

local function holder(inst: Instance?): number?
	local id = if inst then tonumber(inst:GetAttribute("HeldBy")) or 0 else 0
	return if id ~= 0 then id else nil
end

-- quem está com a mão no caixa ou num item desta loja (ou o ladrão rival que enche o saco aqui)
local function robber(life: Life): (number | string)?
	local by: (number | string)? = holder(life.Register)
	for _, item in if life.Items and not by then life.Items:GetChildren() else {} do
		by = by or holder(item)
	end
	local rivals = if by or not life.Shop then nil else Workspace:FindFirstChild("Rivals")
	for _, box in if rivals then rivals:GetChildren() else {} do
		local leg = RivalRules.Leg(box:GetAttribute("Leg"))
		if leg and leg.Kind == "grab" and ((box :: Model):GetPivot().Position - life.At).Magnitude < C.Rival then
			by = box.Name
		end
	end
	return by
end

-- quem está mais perto do atendente, até `far` studs
local function closest(at: Vector3, far: number): (BasePart?, number, number?)
	local best: BasePart?, dist, who = nil, far, nil :: number?
	for _, player in Players:GetPlayers() do
		local _, root = SceneKit.Body(player)
		if root then
			local d = (root.Position - at).Magnitude
			if d < dist then
				best, dist, who = root, d, player.UserId
			end
		end
	end
	return best, dist, who
end

local function think(life: Life, now: number)
	local root, dist, who = closest(life.At, C.Gaze.Far)
	life.Near = root
	local by = robber(life)
	local film = Cutscenes.Busy()
	local kind = Rules.Step(life.Mind, now, { Danger = by ~= nil or now < life.Alarm, By = by, Who = if dist < C.Near then who else nil, Film = film }, C, function(k)
		return long(life, k)
	end, math.random)
	if kind then
		play(life, kind)
	end
end

-- a estátua que ele substitui: some (com a sombra) só desta tela
local function veil(life: Life)
	for _, part in if life.Twin then life.Twin:GetDescendants() else {} do
		if part:IsA("BasePart") then
			part.LocalTransparencyModifier = if life.Shown then 1 else 0
			if part.CastShadow or part:GetAttribute("Shade") then
				part:SetAttribute("Shade", true)
				part.CastShadow = not life.Shown
			end
		end
	end
end

-- a mania dele já tem as contas feitas? (quem tem estátua só entra no lugar dela pronto para se mexer)
local function ready(life: Life): boolean
	local clip = BodyClips.Get(life.Clips.Name(life.Person.Id, "Idle")) :: any
	return clip ~= nil and not clip.Make
end

local function show(life: Life, on: boolean, now: number)
	life.Shown = on
	veil(life)
	life.Model.Parent = if on then folder else nil
	if life.Stand then
		life.Stand.Parent = if on then folder else nil
	end
	if on then
		life.Mind, life.Think = Rules.New(now), 0
		life.Turn = Vector3.zero
		BodyAnim.Play(life.Model, "ClerkGaze")
	else
		halt(life)
		props(life, 0)
	end
end

local function step(life: Life, now: number, dt: number, eye: Vector3, low: boolean)
	local on = not low and (life.At - eye).Magnitude < (if life.Shown then C.Far + C.Slack else C.Far) and (not life.Twin or (life.Twin:IsDescendantOf(Workspace) and (life.Shown or ready(life))))
	if on ~= life.Shown then
		show(life, on, now)
	end
	if not on then
		return
	end
	if now >= life.Think then
		life.Think = now + C.Think
		think(life, now)
	end
	if life.Kind ~= life.Mind.Do then
		play(life, life.Mind.Do, if life.Mind.Do == "Idle" and not life.Twin then math.random() * 3 else nil) -- (a mania de quem tem estátua começa na pose dela)
	end
	local before = life.Clock.at
	local t = before + dt
	if life.Loop then
		t %= life.Long
	end
	life.Clock.at = t
	if life.Kind then
		local still = SceneKit.Still() -- "menos movimento": o BodyAnim segura o clipe que se repete no primeiro instante, e as peças são as desse instante
		props(life, if still and life.Loop then 0 else t)
		if not still then
			beats(life, before, t)
		end
	end
	face(life, now)
	gaze(life, dt)
end

function Clerks.Step(dt: number)
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local now, eye, low = os.clock(), camera.CFrame.Position, SceneKit.Low()
	for _, life in lives do
		local ok, err = pcall(step, life, now, dt, eye, low)
		if not ok and not warned then
			warned = true
			warn("[Clerks]", err)
		end
	end
end

function Clerks.Head(shop: Instance): BasePart?
	local life = lives[shop.Name]
	return if life and life.Shown then life.Head else nil
end

function Clerks.Act(id: string, kind: string): number?
	local life = lives[id]
	if not (life and life.Shown and play(life, kind)) then
		return nil
	end
	life.Mind.Do, life.Mind.Since = kind, os.clock() -- acabou: o CounterRules o devolve à mania
	return life.Person.Hand or 0
end

---------------------------------------------------------------------
-- Quem atende onde
---------------------------------------------------------------------

local function shopOf(id: string): Instance?
	for _, name in SHOPS do
		local place = Workspace:WaitForChild(name, 30)
		local shop = place and place:FindFirstChild(id)
		if shop then
			return shop
		end
	end
	return nil
end

-- a estátua de quem tem uma no mapa; nil = não é a época dele
local function twinOf(twin: { string }): Instance?
	local map = Workspace:WaitForChild("Map", 30)
	local home = map and map:WaitForChild(twin[1], 30)
	for _, m in if home then home:GetChildren() else {} do
		if m:GetAttribute("Model3D") == twin[2] and m:FindFirstChild("Anchor") then
			return m
		end
	end
	return nil
end

-- o chão dele, de frente para onde olha
local function floorOf(person: any, shop: Instance?, twin: Instance?): CFrame?
	local place = person.Place
	local anchor = twin and twin:FindFirstChild("Anchor")
	if anchor and anchor:IsA("BasePart") then
		return anchor.CFrame
	end
	if place then
		return CFrame.new(place[1], place[2], place[3]) * CFrame.Angles(0, math.rad(place[4]), 0)
	end
	local counter = shop and shop:FindFirstChild("Counter")
	local center = shop and shop:FindFirstChild("FrontDoor") and (shop:FindFirstChild("FrontDoor") :: Instance):FindFirstChild("Center")
	if not (counter and counter:IsA("BasePart") and center and center:IsA("BasePart")) then
		return nil
	end
	local p, s = counter.Position, counter.Size
	local x, y, z, ox, oz = Rules.Spot({ p.X, p.Y, p.Z, s.X, s.Y, s.Z }, { center.Position.X, center.Position.Z }, person.Spot)
	return CFrame.lookAt(Vector3.new(x, y, z), Vector3.new(x + ox, y, z + oz))
end

local function hire(source: Instance, look: any, clips: any)
	local person = if look then look.People[tonumber(source:GetAttribute("Outfit")) or 0] else nil
	local twin = if person and person.Twin then twinOf(person.Twin) else nil
	local shop = if person and not person.Place and not person.Twin then shopOf(person.Kind) else nil
	local floor = if person then floorOf(person, shop, twin) else nil
	if not (person and floor) or lives[person.Kind] then
		return
	end
	local model = source:Clone() :: Model
	local root = model:FindFirstChild("HumanoidRootPart")
	if not (root and root:IsA("BasePart")) then
		return
	end
	root.CFrame = floor * CFrame.new(0, (tonumber(model:GetAttribute("HipHeight")) or 2) + root.Size.Y / 2, 0)
	model.Name = "Clerk_" .. person.Kind
	local stand = model:FindFirstChild("Stand")
	if stand and stand:IsA("Model") then -- o estrado fica no chão quando ele se mexe
		stand.Name = model.Name .. "_Stand"
		stand.Parent = nil
		stand:PivotTo(floor)
	end
	-- uma peça pode aparecer em mais de um trecho: as linhas dela mandam juntas
	local list: { Prop }, byLabel: { [string]: Prop } = {}, {}
	local wear = model:FindFirstChild("Wear")
	for _, row in person.Props or {} do
		local prop = byLabel[row.Label]
		if not prop then
			prop = { Rows = {}, Parts = {}, On = nil }
			for _, part in if wear then wear:GetChildren() else {} do
				if part:IsA("BasePart") and part.Name == row.Label then
					part.Transparency = 1
					part:SetAttribute("Full", part.Size)
					table.insert(prop.Parts, part)
				end
			end
			byLabel[row.Label] = prop
			table.insert(list, prop)
		end
		table.insert(prop.Rows, row)
	end
	local head = model:FindFirstChild("Head")
	local life: Life = {
		Model = model, Root = root, Head = if head and head:IsA("BasePart") then head else nil, Stand = if stand and stand:IsA("Model") then stand else nil, Twin = twin,
		Person = person, Look = look, Clips = clips, Shop = shop, Register = shop and shop:FindFirstChild("Register"), Items = shop and shop:FindFirstChild("LootItems"),
		At = floor.Position + Vector3.new(0, 3, 0), Mind = Rules.New(os.clock()), Alarm = 0, Think = 0, Near = nil,
		Kind = nil, Halt = nil, Clock = { at = 0 }, Long = 1, Loop = false, Props = list, Turn = Vector3.zero, Wide = nil, Blink = 0, Shown = false,
	}
	lives[person.Kind], byModel[model] = life, life
	if twin then -- a peça da estátua que chega depois (o modelo entrando no lugar dos blocos)
		twin.DescendantAdded:Connect(function()
			if life.Shown then
				task.defer(veil, life)
			end
		end)
	end
end

-- o alarme de uma loja (o mesmo aviso que o Crowd escuta)
local function siren(at: any, extra: any)
	local shop = if typeof(at) == "Instance" then at:FindFirstAncestorWhichIsA("Model") else nil
	local life = if shop then lives[shop.Name] else nil
	if life then
		local over = type(extra) == "table" and (extra.stop == true or extra.on == false)
		life.Alarm = if over then 0 else os.clock() + C.Alarm
	end
end

function Clerks.Start()
	if started or not C.On then
		return
	end
	started = true
	local f = Instance.new("Folder")
	f.Name = "Clerks"
	f.Parent = Workspace
	folder = f
	for _, crew in CREWS do
		local look = (Config :: any)[crew.Look]
		if look and #look.People > 0 then
			task.spawn(function()
				local bodies = ReplicatedStorage:WaitForChild(crew.Bodies, 90)
				if not bodies then
					return -- sem os modelos: no alarme sobe alguém da rua, como antes (Crowd)
				end
				local clips = crew.Clips()
				clips.Register(BodyClips.Clips, look)
				local function whole(body: Instance)
					BodyAnim.Arrived(body) -- a cópia sai deste corpo: ele tem de estar inteiro
					hire(body, look, clips)
				end
				bodies.ChildAdded:Connect(function(body)
					task.wait()
					whole(body)
				end)
				for _, body in bodies:GetChildren() do
					task.spawn(whole, body)
				end
				-- as contas dos clipes, na fila: primeiro os de quem está na loja mais perto
				local todo: { { Shop: string, List: { any }, At: number } } = {}
				for _, person in look.People do
					local list = {}
					for _, kind in KINDS do
						local clip = BodyClips.Get(clips.Name(person.Id, kind))
						if clip then
							table.insert(list, clip)
						end
					end
					table.insert(todo, { Shop = person.Kind, List = list, At = 1 })
				end
				ClipCook.Add(function(): (any, number?)
					local camera = Workspace.CurrentCamera
					local eye = if camera then camera.CFrame.Position else Vector3.zero
					local best, least = nil, math.huge
					for _, who in todo do
						local at, life = ClipCook.Next(who.List, who.At), lives[who.Shop]
						who.At = at or #who.List + 1
						local score = if at then (if life then (life.At - eye).Magnitude else Config.BodyAnim.Gone) + Config.BodyAnim.Rank * at else math.huge
						if score < least then
							best, least = who.List[who.At], score
						end
					end
					return best, least
				end)
			end)
		end
	end
	task.spawn(function()
		local remotes = ReplicatedStorage:WaitForChild("Remotes", 30)
		local effect: any = remotes and remotes:WaitForChild("Effect", 30)
		if effect then
			effect.OnClientEvent:Connect(function(name: any, at: any, extra: any)
				if name == "Siren" then
					siren(at, extra)
				end
			end)
		end
	end)
	RunService.PreRender:Connect(Clerks.Step)
end

return Clerks
