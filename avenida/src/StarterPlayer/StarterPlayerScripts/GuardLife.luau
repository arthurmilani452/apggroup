--[[
	GuardLife (ModuleScript em StarterPlayer > StarterPlayerScripts): a vida dos policiais e dos seguranças das lojas feitos no Blender (o GuardBody põe neles o
	atributo Body, o Id da pessoa: Shared/Crew). O servidor decide tudo; aqui é só o corpo e a cara, na tela de cada um e só de quem está perto:
	  • parado, andando ou correndo pela velocidade no chão, com a mania e o passo de cada um (o pé não patina)
	  • Chasing    viu o ladrão: o pulo de susto, o grito e a sobrancelha de bravo; Health caiu: levou uma e fecha o olho
	  • Knocked    cai do jeito dele e fica sentado, tonto; Back: levanta e volta a pé
	  • Gloat, Tired   comemora, bufa
	  • Arrive, Leave  o reforço: sai de dentro da porta dos fundos, e entra nela de volta (Leave = quantos studs faltam até sumir lá dentro). O lugar dele, no
	                   servidor, é em frente à porta: quem anda esse pedaço é só o desenho
	  • o que o jogo pede pelo nome de todo mundo (o soco, o bote, o tombo na banana, o pânico) sai do jeito dele, pelo BodyAnim.Swap, e a arma com o som dela
	Os clipes são dos módulos da turma (PoliceClips, StaffClips, EliteClips, KeeperClips) e as contas de cada um são feitas aos poucos, depois que o jogo entrou.
	  • GuardLife.Start()   liga      • GuardLife.Step(dt)   um quadro      • GuardLife.Lives   quem está vivo: { [Model] = ... } (as conferências leem)
	  • GuardLife.Idle(model) -> (é um destes?, em que segundo da mania está)       GuardLife.Act(model, clipe) -> a função que dá o corpo dele num segundo do clipe
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local ClipRig = require(Shared:WaitForChild("ClipRig"))
local Config = require(Shared:WaitForChild("Config"))
local Crew = require(Shared:WaitForChild("Crew"))
local PoliceDress = require(Shared:WaitForChild("PoliceDress"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local ClipCook = require(script.Parent:WaitForChild("ClipCook"))
local CopLights = require(script.Parent:WaitForChild("CopLights"))
local FX = require(script.Parent:WaitForChild("FX"))
local Pedestrians = require(script.Parent:WaitForChild("Pedestrians"))

local CLIPS: { [string]: any } = {
	PoliceLook = require(Shared:WaitForChild("PoliceClips")),
	StaffLook = require(Shared:WaitForChild("StaffClips")),
	EliteLook = require(Shared:WaitForChild("EliteClips")),
	KeeperLook = require(Shared:WaitForChild("KeeperClips")),
	BeastLook = require(Shared:WaitForChild("BeastClips")), -- a onça da tropa
}

local GuardLife = {}

local L, AI = Config.GuardLook.Life, Config.GuardAI
local BLINK = Config.PedestrianLook.Blink
local player = Players.LocalPlayer

type Life = {
	Model: Model, Root: BasePart, Person: any, Look: any, Clips: any, Fast: number,
	Base: any, Lights: CopLights.Lights?, -- a ficha de quem os clipes são (na tropa nova, a mesma pessoa no PoliceLook); o que acende quando ele vê o ladrão
	Kind: string?, Halt: (() -> ())?, Walk: { at: number, walks: boolean }?, -- o que o corpo faz agora, e a parte da passada
	From: number, -- quando a mania começou
	At: Vector3, Speed: number,
	Down: boolean, Sat: boolean, Since: number, -- caído; já está sentado (a queda tocou); desde quando
	Chasing: boolean, Gloat: boolean, Arrive: boolean, Health: number, Jumped: number, -- como estava no quadro anterior; quando levou o último susto
	Turn: number, Loud: number, Shut: number, Blink: number, Grim: boolean?, Wide: boolean, Closed: boolean, -- o golpe da vez; até quando grita e fica de olho fechado
	Lids: number, -- quanto o olho está aberto na mania (1 = aberto; o que dorme em pé fecha)
	Shift: CFrame, Came: number?, Went: number?, Facing: CFrame, Swivel: CFrame, -- a porta dos fundos (doorway): o desenho fora do lugar, desde quando, e para onde olhava
	Cap: { [Weld]: CFrame }, Loose: boolean, -- as peças do chapéu, cada uma no lugar dela; e se agora elas estão fora
	Hop: { Kind: string, At: number, Long: number, Till: number }?, -- o pulo do chapéu: em que clipe e desde quando
}

local lives: { [Model]: Life } = {}
GuardLife.Lives = lives
local started, warned = false, false

---------------------------------------------------------------------
-- O corpo
---------------------------------------------------------------------

-- nil enquanto a conta deste clipe não ficou pronta (a fila do ClipCook as faz aos poucos)
local function nameOf(life: Life, kind: string): string?
	local name = life.Clips.Name(life.Person.Id, kind)
	local clip = BodyClips.Get(name) :: any
	return if clip and not clip.Make then name else nil
end

-- as pernas são de quem está correndo: o susto, o golpe e a pancada só mandam nelas com ele parado
local function legsOf(life: Life): () -> number
	return function()
		return 1 - math.clamp((life.Speed - L.Legs[1]) / (L.Legs[2] - L.Legs[1]), 0, 1)
	end
end

-- o chapéu pula na cabeça: no susto e no pânico (toss) e a cada passada de quem corre (quanto, é o Crew.Hat que diz)
local function hat(life: Life, now: number)
	if not next(life.Cap) then
		return
	end
	local hop, walk, up, tilt = life.Hop, life.Walk, 0, 0
	if hop and (now >= hop.Till or life.Down) then
		hop, life.Hop = nil, nil
	end
	if hop then
		up, tilt = Crew.Hat(life.Clips, life.Person.Id, hop.Kind, (now - hop.At) / hop.Long)
	elseif life.Kind == "Run" and walk then
		up, tilt = Crew.Hat(life.Clips, life.Person.Id, "Run", walk.at / BodyClips.Get(life.Clips.Name(life.Person.Id, "Run")).Length)
	end
	local loose = up ~= 0 or tilt ~= 0
	if loose or life.Loose then
		local move = CFrame.new(0, up, 0) * CFrame.Angles(0, 0, math.rad(tilt))
		for weld, rest in life.Cap do
			weld.C0 = move * rest
		end
	end
	life.Loose = loose
end

local function toss(life: Life, kind: string, seconds: number?)
	local clip = BodyClips.Get(life.Clips.Name(life.Person.Id, kind))
	if clip then
		local now = os.clock()
		life.Hop = { Kind = kind, At = now, Long = clip.Length, Till = now + (seconds or clip.Length) }
	end
end

local function capOf(model: Model, person: any): { [Weld]: CFrame }
	local wear, cap = model:FindFirstChild("Wear"), {}
	for _, piece in if wear and person.Hat then wear:GetChildren() else {} do
		local weld = if table.find(person.Hat, piece.Name) then piece:FindFirstChildOfClass("Weld") else nil
		if weld then
			cap[weld] = weld.C0
		end
	end
	return cap
end

local function over(life: Life, kind: string, opts: any?)
	local name = nameOf(life, kind)
	if name then
		BodyAnim.Play(life.Model, name, opts or { legs = legsOf(life) })
		toss(life, kind)
	end
end

local function halt(life: Life)
	if life.Halt then
		life.Halt()
	end
	life.Kind, life.Halt, life.Walk = nil, nil, nil
end

-- parado, andando ou correndo
local function carry(life: Life, dt: number)
	local model = life.Model
	local kind = Crew.Pick({ Speed = life.Speed, Chasing = life.Chasing, Tired = model:GetAttribute("Tired") == true, Now = life.Kind, Fast = life.Fast })
	if kind ~= life.Kind then
		local name = nameOf(life, kind)
		halt(life)
		if not name then
			return -- as contas dele ainda não ficaram prontas
		end
		local walk = if kind == "Walk" or kind == "Run" then { at = 0, walks = true } else nil
		local from = if model:GetAttribute("HomeGuard") then 0 else math.random() * 2 -- (o da casa tem hora certa: o HomeKeeper solta o Z e os barulhos no tempo dela)
		local stop = BodyAnim.Play(model, name, walk or { from = from })
		if not stop then
			return
		end
		life.Kind, life.Halt, life.Walk, life.From = kind, stop, walk, os.clock() - from
	end
	local walk = life.Walk
	if walk then
		walk.at += dt * life.Clips.Rate(life.Person, kind, life.Speed)
	end
end

---------------------------------------------------------------------
-- A cara
---------------------------------------------------------------------

local function show(life: Life, labels: { string }?, on: boolean)
	local wear = life.Model:FindFirstChild("Wear")
	for _, part in if wear and labels then wear:GetChildren() else {} do
		if part:IsA("BasePart") and table.find(labels :: { string }, part.Name) then
			part.Transparency = if on then 0 else 1
		end
	end
end

-- quem dorme na mania dorme de olho fechado: o módulo da turma diz quanto ele abre (Eyes), em oito passos, para a tela só mexer quando muda
local function lids(life: Life, now: number): number
	local eyes, model = life.Clips.Eyes, life.Model
	local clip = if eyes and life.Kind == "Idle" then BodyClips.Get(life.Clips.Name(life.Person.Id, "Idle")) else nil
	if not clip or life.Chasing or life.Gloat or model:GetAttribute("Awake") == true or now < life.Loud or now < life.Shut then
		return 1
	end
	local u = if player:GetAttribute("LessMotion") == true then 0 else (now - life.From) / clip.Length % 1
	return math.max(0.12, math.round(8 * eyes(life.Person.Id, "Idle", u)) / 8)
end

-- o olho, a viseira e a sirene da tropa nova. De longe (far) ela fica acesa sem piscar
local function lamps(life: Life, now: number, far: boolean)
	local lights = life.Lights
	if lights then
		CopLights.Set(lights, life.Chasing and not life.Down, if far then nil else CopLights.Beat(now))
	end
end

local function face(life: Life, now: number)
	local grim = life.Chasing and not life.Down
	if grim ~= life.Grim then
		life.Grim = grim
		show(life, life.Person.Calm, not grim)
		show(life, life.Person.Angry, grim)
	end
	local closed = now < life.Shut
	if closed ~= life.Closed then
		life.Closed = closed
		show(life, life.Person.Wink, closed)
	end
	local wide = now < life.Loud
	if wide ~= life.Wide then
		life.Wide = wide
		Pedestrians.Face(life.Model, wide, life.Look)
	end
	local open = lids(life, now)
	if open ~= life.Lids then
		life.Lids = open
		if not wide then
			Pedestrians.Eyes(life.Model, open)
		end
	end
	if now >= life.Blink then
		if life.Blink > 0 and not wide and not closed and open == 1 then
			Pedestrians.Eyes(life.Model, 0.12)
			task.delay(BLINK.Time, function()
				if life.Model.Parent and not life.Wide and life.Lids == 1 then
					Pedestrians.Eyes(life.Model, 1)
				end
			end)
		end
		life.Blink = now + BLINK.Every[1] + (BLINK.Every[2] - BLINK.Every[1]) * math.random()
	end
end

---------------------------------------------------------------------
-- O que aconteceu com ele
---------------------------------------------------------------------

local function on(model: Model, name: string): boolean
	return model:GetAttribute(name) == true
end

local function news(life: Life, now: number)
	local model = life.Model
	local knocked = on(model, "Knocked")
	local down = knocked and not on(model, "Back")
	local health = tonumber(model:GetAttribute("Health")) or 0
	if down ~= life.Down then
		life.Down, life.Since = down, now
		if down then
			halt(life)
			life.Loud = now + L.Yell
		else
			life.Sat = false
			over(life, "Up", {})
		end
	elseif health < life.Health and not knocked then
		over(life, "Hit")
		life.Shut = now + L.Wince
	end
	life.Health = health
	local chasing = on(model, "Chasing")
	if chasing and not life.Chasing and not knocked and now - life.Jumped > L.Again then
		life.Jumped, life.Loud = now, now + L.Yell
		over(life, "Alert")
	end
	life.Chasing = chasing
	local gloat, arrive = on(model, "Gloat"), on(model, "Arrive")
	if gloat and not life.Gloat then
		life.Loud = now + L.Yell
		over(life, "Gloat")
	end
	if arrive and not life.Arrive then
		over(life, "Arrive", {})
	end
	life.Gloat, life.Arrive = gloat, arrive
end

-- o pedaço que só o desenho anda: de dentro da parede para o lugar dele, tropeçando, e do lugar dele para dentro
local function doorway(life: Life, now: number)
	local X = AI.Extra
	local leave = tonumber(life.Model:GetAttribute("Leave"))
	local function shift(): CFrame
		return life.Shift
	end
	if leave then
		if not life.Went then -- o servidor o virou de uma vez para a porta: aqui ele se vira em Turn s
			life.Went, life.Swivel = now, life.Root.CFrame.Rotation:Inverse() * life.Facing
			BodyAnim.Shift(life.Model, shift)
		end
		local t = now - (life.Went :: number)
		life.Shift = CFrame.new(0, 0, -math.min(leave, t * AI.Back.Speed)) * life.Swivel:Lerp(CFrame.identity, math.min(1, t / X.Turn))
		life.Speed = AI.Back.Speed -- anda parado no lugar: o passo é o da velocidade de volta
	elseif life.Came then
		local left = math.max(0, 1 - (now - life.Came) / X.In)
		life.Shift = CFrame.new(0, 0, X.Deep * left ^ 2)
		if left == 0 then
			life.Came = nil
			BodyAnim.Shift(life.Model, nil)
		end
	elseif on(life.Model, "Arrive") and not life.Arrive then
		life.Came, life.Shift = now, CFrame.new(0, 0, X.Deep)
		BodyAnim.Shift(life.Model, shift)
	end
	life.Facing = life.Root.CFrame.Rotation
end

local function step(life: Life, now: number, dt: number, eye: Vector3, far: number)
	local at = life.Root.Position
	local moved = Vector3.new(at.X - life.At.X, 0, at.Z - life.At.Z).Magnitude
	life.At = at
	if moved < L.Jump then -- (mais que isto num quadro só: foi posto noutro lugar)
		life.Speed += (moved / math.max(dt, 1e-3) - life.Speed) * math.min(1, dt / L.Smooth)
	end
	doorway(life, now)
	if (at - eye).Magnitude > far then
		halt(life)
		life.Hop = nil
		hat(life, now)
		life.Chasing, life.Arrive, life.Health = on(life.Model, "Chasing"), on(life.Model, "Arrive"), tonumber(life.Model:GetAttribute("Health")) or 0
		if not on(life.Model, "Knocked") or on(life.Model, "Back") then -- levantou-se enquanto ninguém olhava: de perto ele já está de pé, e a próxima queda começa do zero
			life.Down, life.Sat = false, false
		end
		lamps(life, now, true)
		return
	end
	news(life, now)
	if not life.Down then
		carry(life, dt)
	elseif not life.Sat and now - life.Since > L.Late then -- quem chegou depois do tombo já o encontra sentado
		life.Sat = true
		BodyAnim.Play(life.Model, "Dizzy", { seconds = 60, from = ClipRig.FallTime + 0.2 })
	end
	hat(life, now)
	face(life, now)
	lamps(life, now, false)
end

---------------------------------------------------------------------
-- Quem existe
---------------------------------------------------------------------

local function add(model: Instance)
	if not model:IsA("Model") or lives[model] then
		return
	end
	local person, lookName = Crew.Find(Config, model:GetAttribute("Body"))
	local root = model:FindFirstChild("HumanoidRootPart")
	if not (person and lookName and root and root:IsA("BasePart")) then
		return
	end
	local base, look = person, (Config :: any)[lookName]
	local lights = CopLights.Of(model)
	local troop = if lights then PoliceDress.Person(Config, base.Id) else nil
	if troop then -- da tropa nova: os rótulos do rosto e do quepe são os da ficha dela (a onça também acende, mas a ficha é a dela mesma)
		person, look = troop, Config.TroopLook
	end
	lives[model] = {
		Base = base, Lights = lights,
		Model = model, Root = root, Person = person, Look = look, Clips = CLIPS[lookName], Fast = (Crew.Fast :: any)[lookName],
		Kind = nil, Halt = nil, Walk = nil, From = 0, At = root.Position, Speed = 0, Down = false, Sat = false, Since = 0,
		Chasing = on(model, "Chasing"), Gloat = on(model, "Gloat"), Arrive = false, Health = tonumber(model:GetAttribute("Health")) or 0, Jumped = -100,
		Turn = 0, Loud = 0, Shut = 0, Blink = 0, Grim = nil, Wide = false, Closed = false, Lids = 1,
		Shift = CFrame.identity, Came = nil, Went = nil, Facing = root.CFrame.Rotation, Swivel = CFrame.identity,
		Cap = capOf(model, person), Loose = false, Hop = nil,
	}
	doorway(lives[model], os.clock())
end

function GuardLife.Step(dt: number)
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local now, eye = os.clock(), camera.CFrame.Position
	local far = if player:GetAttribute("LowGfx") == true then Config.BodyAnim.FarLow else Config.BodyAnim.Far
	for model, life in lives do
		if not model:IsDescendantOf(Workspace) or not life.Root.Parent then
			halt(life)
			lives[model] = nil
			continue
		end
		local ok, err = pcall(step, life, now, dt, eye, far)
		if not ok and not warned then
			warned = true
			warn("[GuardLife]", err)
		end
	end
end

function GuardLife.Idle(model: Model): (boolean, number?)
	local life = lives[model]
	if not life then
		return false, nil
	end
	return true, if life.Kind == "Idle" then os.clock() - life.From else nil
end

-- para a cópia dele que uma cena move
function GuardLife.Act(model: Model, kind: string): ((t: number) -> { [string]: { number } })?
	local life = lives[model]
	local name = if life then nameOf(life, kind) else nil
	local clip = if name then BodyClips.Get(name) else nil
	if not clip then
		return nil
	end
	return function(t)
		return BodyClips.Sample(clip, math.clamp(t, 0, clip.Length))
	end
end

---------------------------------------------------------------------
-- O que o jogo pede pelo nome de todo mundo
---------------------------------------------------------------------

local function swap(model: Model, asked: string, given: any): (string?, any)
	local life = lives[model]
	local kind = if life then Crew.Own(life.Clips.Kinds, asked, life.Turn + 1) else nil
	local name = if life and kind then nameOf(life, kind) else nil
	if not (life and kind and name) then
		return nil, nil
	end
	local opts = table.clone(given or {})
	if asked == "Punch" then
		life.Turn += 1
		life.Loud = os.clock() + L.Yell / 2
		opts.legs = legsOf(life)
	elseif asked == "Panic" then
		toss(life, kind, tonumber(opts.seconds))
	elseif asked == "Dizzy" then
		life.Sat = true
	elseif asked == "Slip" and nameOf(life, "Up") then -- o servidor o solta no fim do tempo: antes disso ele já se levantou
		local whole = tonumber(opts.seconds) or L.Slip
		opts.seconds = math.max(ClipRig.FallTime, whole - L.Up)
		task.delay(opts.seconds, function()
			if lives[model] == life and not life.Down then
				over(life, "Up", {})
			end
		end)
	end
	return name, opts
end

local function sound(by: any): any
	local life = if typeof(by) == "Instance" then lives[by] else nil
	return if life then life.Person.Swing else nil
end

function GuardLife.Start()
	if started then
		return
	end
	started = true
	BodyAnim.Swap = swap
	FX.GuardSound = sound
	for _, where in { "Guards", "Police" } do
		task.spawn(function()
			local folder = Workspace:WaitForChild(where, 60)
			if not folder then
				return
			end
			-- o boneco novo chega em pedaços, em mais de um quadro: só entra na conta inteiro
			local function whole(child: Instance)
				BodyAnim.Arrived(child)
				if child:GetAttribute("Body") then
					child:WaitForChild("HumanoidRootPart", 10)
				end
				add(child)
			end
			folder.ChildAdded:Connect(function(child)
				if not on(child, "Arrive") then
					task.wait() -- os atributos chegam com o boneco
					whole(child)
					return
				end
				-- o reforço nasce atrás da porta: até o desenho dele ir para lá, ninguém o vê parado em frente a ela
				local function veil(d: Instance, share: number)
					if d:IsA("BasePart") then
						d.LocalTransparencyModifier = share
					end
				end
				local late = child.DescendantAdded:Connect(function(d)
					veil(d, 1)
				end)
				for _, d in child:GetDescendants() do
					veil(d, 1)
				end
				task.wait()
				whole(child)
				late:Disconnect()
				for _, d in child:GetDescendants() do
					veil(d, 0)
				end
			end)
			for _, child in folder:GetChildren() do
				task.spawn(whole, child)
			end
		end)
	end
	RunService.PreRender:Connect(GuardLife.Step)
	-- as contas de cada clipe vão para a fila (ClipCook): primeiro os de quem está perto, e de cada um os de todo dia antes dos raros
	local todo: { { Person: any, List: { any }, At: number } } = {}
	for name, clips in CLIPS do
		local look = (Config :: any)[name]
		if look then
			clips.Register(BodyClips.Clips, look)
			for _, person in look.People do
				local list = {}
				for _, kind in L.First do
					local clip = BodyClips.Get(clips.Name(person.Id, kind)) :: any
					if clip then
						table.insert(list, clip)
						clip.Down = if kind == "Fall" then true else clip.Down -- pode tocar em quem está nocauteado (BodyAnim)
					end
				end
				table.insert(todo, { Person = person, List = list, At = 1 })
			end
		end
	end
	ClipCook.Add(function(): (any, number?)
		local camera = Workspace.CurrentCamera
		local eye, near = if camera then camera.CFrame.Position else Vector3.zero, {} :: { [any]: number }
		for _, life in lives do
			near[life.Base] = math.min(near[life.Base] or math.huge, (life.Root.Position - eye).Magnitude)
		end
		local best, least = nil, math.huge
		for _, who in todo do
			local at = ClipCook.Next(who.List, who.At)
			who.At = at or #who.List + 1
			local score = if at then (near[who.Person] or Config.BodyAnim.Gone) + Config.BodyAnim.Rank * at else math.huge
			if score < least then
				best, least = who.List[who.At], score
			end
		end
		return best, least
	end)
end

return GuardLife
