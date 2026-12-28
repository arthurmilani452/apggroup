--[[
	Pedestrians (ModuleScript em StarterPlayer > StarterPlayerScripts): gente andando nas calçadas e na praça (Task 34, spec
	A.5), só na tela de cada jogador. Puro enfeite: nada colide, entra em consulta ou dispara toque, e o servidor nem sabe deles
	(não mexem no jogo, nos seguranças nem na polícia).
	  • Pedestrians.Start()      espera os corpos e liga o laço (o ClientMain chama, num pcall)
	  • Pedestrians.Siren(at)    o alarme de uma loja (Remotes.Effect "Siren", `at` = a peça Alarm): quem está a até
	                             Config.Pedestrians.FleeRadius da porta da frente dessa loja leva um susto e corre para longe
	  • Pedestrians.Each(fn)     só para ler (Task 35, os cachorros e gatos do Critters; o Crowd): fn(id, walker, lane, awake, model, acting)
	                             para cada pedestre de agora
	  • Pedestrians.Face(model, scared)  a cara de susto (olhos arregalados, boca aberta) ou a de sempre
	  • Pedestrians.Eyes, Tracks e Stride  o piscar e o andar do Roblox, para os ladrões rivais (Rivals)
	Como funciona:
	  - cada pedestre é uma pessoa de Config.PedestrianLook.People, das que andam na zona da pista dele, a menos repetida da rua (PedRig.Pick);
	  - os corpos são os que o servidor monta (ServerScriptService/Game/PedestrianBodies) em ReplicatedStorage.PedestrianBodies;
	    sem a pasta em Config.PedestrianLook.BodyWait s, nenhum pedestre, em silêncio. A pasta aparece com o primeiro corpo pronto:
	    a tela espera mais BodyWait s pelos outros (até o Count, ou o Ready do servidor) e segue com os que chegaram;
	  - as pistas são as peças fantasmas Lane do Workspace.Map.Walkways (o gerador, world.build_walkways); as contas (pistas,
	    sorteio, passo, fuga) são do Shared/WalkPlan (testado no Lune);
	  - Config.Pedestrians.PerPlayer pedestres (LowGfx com "gráficos baixos", o atributo LowGfx do jogador; LowMore no segundo degrau do
	    AutoGfx; quando é ele que liga, quem sobra vai embora quando ninguém está olhando) nas pistas de
	    WalkPlan.Near da zona onde a câmera está (Workspace.Zones; fora delas, a praça): ao mudar de zona, quem ainda está
	    perto fica e os outros renascem nas pistas que entraram agora (longe da vista), trocando de pessoa se ela não é de lá;
	  - um laço só (RunService.Heartbeat) a 30 passos por segundo move todos pelo CFrame da HumanoidRootPart ancorada e escolhe
	    a animação pelo GuardPose (parado Idle, andando Walk, correndo Run, as do Config.Animations.Guard) no Animator do
	    AnimationController; a mais de Config.PedestrianLook.Range studs da câmera o boneco fica parado e sem animação;
	  - a até Config.PedestrianLook.Near studs entra por cima o jeito de cada um (os clipes do Shared/PedClips, pelo BodyAnim): o andar, a mania na ponta da
	    calçada, o pulo do susto, a fuga, o tchau para quem passa, o piscar e a bola do craque. Com "menos movimento", nada disso: o andar do Roblox;
	  - o laço roda num pcall: um erro avisa uma vez, tira os pedestres e não derruba nada da tela.
	A peça Alarm fica no telhado, no fundo da loja (a ~70 studs da calçada nas lojas grandes da Task 16c): a fuga conta a
	distância da porta da frente (FrontDoor.Center da loja dela), que é o que quem está na calçada vê.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local GfxRules = require(Shared:WaitForChild("GfxRules"))
local GuardPose = require(Shared:WaitForChild("GuardPose"))
local PedClips = require(Shared:WaitForChild("PedClips"))
local PedRig = require(Shared:WaitForChild("PedRig"))
local RaceRules = require(Shared:WaitForChild("RaceRules"))
local WalkPlan = require(Shared:WaitForChild("WalkPlan"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))

local Pedestrians = {}

local P = Config.Pedestrians
local LOOK = Config.PedestrianLook
local ANIM = Config.Animations.Guard
local TICK = 1 / 30 -- 30 passos por segundo
local MAX_STEP = 0.25 -- um quadro muito longo (a tela travou) anda no máximo isto (s)
local CHECK_EVERY = 0.5 -- de quanto em quanto tempo confere a zona e os gráficos baixos (s)
local UNSEEN = 6 -- a folga em volta de quem vai embora sem ninguém ver (studs: o corpo e o cachorro dele)
local POSES = { "Idle", "Walk", "Run" }

PedClips.Register(BodyClips.Clips, LOOK)

local player = Players.LocalPlayer

type Anim = { tracks: { [string]: AnimationTrack }, pose: string?, rate: number }
type Fright = { wait: number, left: number, x: number, z: number } -- o susto: quanto falta para o pulo, quanto dura e de onde veio
type Ped = {
	walker: WalkPlan.Walker,
	model: Model,
	root: BasePart,
	lift: number,
	anim: Anim?,
	awake: boolean,
	person: any, -- a linha dela em Config.PedestrianLook.People
	yaw: number, -- para onde o corpo está virado
	kind: string?, -- o clipe próprio que toca agora ("Walk", "Idle", "Scare" ou "Flee")
	since: number,
	rate: number,
	halt: (() -> ())?,
	mute: boolean, -- corpo sem juntas: não adianta tentar tocar de novo
	fright: Fright?,
	scared: boolean,
	ball: { { weld: Weld, offset: CFrame } }, -- as peças da bola e o lugar delas em volta do meio dela
	nextWave: number,
	blink: number, -- quando pisca de novo
	open: number, -- quanto a boca está aberta porque fala sozinho (0 a 1)
}

local lanes: { WalkPlan.Lane } = {}
local bodies: { Model } = {}
local peds: { Ped } = {}
local nearSet: { [number]: boolean } = {}
local zone = -1
local folder: Folder? = nil
local conn: RBXScriptConnection? = nil
local rng = Random.new()
local started = false
local waveAt = 0 -- quando pode sair o próximo tchau da rua

local function rand(a: number, b: number): number
	return rng:NextNumber(a, b)
end

---------------------------------------------------------------------
-- corpos e pistas
---------------------------------------------------------------------

-- os corpos do servidor (em ordem de roupa); {} se a pasta não aparecer em BodyWait s. A pasta aparece com o primeiro corpo
-- pronto (num servidor novo, o resto ainda está montando): espera mais BodyWait s até ter Count corpos (o servidor baixa o Count
-- para os que montou quando acaba) ou o Ready, e segue com os que chegaram (o último deles pode estar chegando: BodyAnim.Arrived)
local function loadBodies(): { Model }
	local source = ReplicatedStorage:WaitForChild("PedestrianBodies", LOOK.BodyWait)
	if not source then
		return {}
	end
	local deadline = os.clock() + LOOK.BodyWait
	while os.clock() < deadline and source:GetAttribute("Ready") ~= true do
		local want = source:GetAttribute("Count")
		if #source:GetChildren() >= (if type(want) == "number" then want else 1) then
			break
		end
		task.wait(0.2)
	end
	local out = {}
	for _, m in source:GetChildren() do
		BodyAnim.Arrived(m, deadline - os.clock())
		local root = m:FindFirstChild("HumanoidRootPart")
		if m:IsA("Model") and root and root:IsA("BasePart") and type(m:GetAttribute("HipHeight")) == "number" then
			table.insert(out, m)
		end
	end
	table.sort(out, function(a, b)
		return (tonumber(a:GetAttribute("Outfit")) or 0) < (tonumber(b:GetAttribute("Outfit")) or 0)
	end)
	return out
end

-- as pistas das peças Lane do Map.Walkways
local function readLanes(): { WalkPlan.Lane }
	local map = Workspace:WaitForChild("Map", 10)
	local walkways = map and map:FindFirstChild("Walkways")
	local parts = {}
	for _, p in if walkways then walkways:GetChildren() else {} do
		local z = p:GetAttribute("Zone")
		if p:IsA("BasePart") and type(z) == "number" then
			local cf = p.CFrame
			local look = cf.LookVector
			table.insert(parts, {
				Pos = { cf.X, cf.Y, cf.Z },
				Size = { p.Size.X, p.Size.Y, p.Size.Z },
				Yaw = math.atan2(-look.X, -look.Z),
				Zone = z,
				PetSide = p:GetAttribute("PetSide"), -- Task 35: para os bichos dos pedestres (o Critters lê pelo Each)
				PetBlocks = p:GetAttribute("PetBlocks"),
			})
		end
	end
	return WalkPlan.Lanes(parts)
end

-- em que zona está o ponto (só x e z: a câmera pode subir acima das caixas): Workspace.Zones, como o ZoneLight; fora, 0
local function zoneAt(position: Vector3): number
	local zones = Workspace:FindFirstChild("Zones")
	for _, box in if zones then zones:GetChildren() else {} do
		local n = box:GetAttribute("Zone")
		if box:IsA("BasePart") and type(n) == "number" then
			local rel = box.CFrame:PointToObjectSpace(Vector3.new(position.X, box.Position.Y, position.Z))
			if math.abs(rel.X) <= box.Size.X / 2 and math.abs(rel.Z) <= box.Size.Z / 2 then
				return n
			end
		end
	end
	return 0
end

local function view(): CFrame?
	local camera = Workspace.CurrentCamera
	return if camera then camera.CFrame else nil
end

local function eye(): Vector3?
	local cf = view()
	return if cf then cf.Position else nil
end

---------------------------------------------------------------------
-- animação (as do Config.Animations.Guard; o GuardPose escolhe)
---------------------------------------------------------------------

local function loadAnim(model: Model): Anim?
	local controller = model:FindFirstChildOfClass("AnimationController")
	local animator = controller and controller:FindFirstChildOfClass("Animator")
	if not animator then
		return nil
	end
	local tracks: { [string]: AnimationTrack } = {}
	for _, pose in POSES do
		local id = ANIM[pose]
		if type(id) == "string" and id ~= "" then
			local animation = Instance.new("Animation")
			animation.AnimationId = id
			local ok, track = pcall(animator.LoadAnimation, animator, animation)
			if ok and track then
				track.Looped = true
				tracks[pose] = track
			end
		end
	end
	return if next(tracks) then { tracks = tracks, pose = nil, rate = 1 } else nil
end

local function setPose(anim: Anim?, pose: string?, rate: number)
	if not anim then
		return
	end
	if pose ~= anim.pose then
		local old = if anim.pose then anim.tracks[anim.pose] else nil
		if old then
			old:Stop(ANIM.Fade)
		end
		anim.pose, anim.rate = pose, rate
		local track = if pose then anim.tracks[pose] else nil
		if track then
			track:Play(ANIM.Fade, 1, rate)
		end
	elseif pose and math.abs(rate - anim.rate) > 0.05 then
		anim.rate = rate
		local track = anim.tracks[pose]
		if track then
			track:AdjustSpeed(rate)
		end
	end
end

---------------------------------------------------------------------
-- pedestres
---------------------------------------------------------------------

local function localFolder(): Folder
	local f = folder
	if f and f.Parent then
		return f
	end
	local created = Instance.new("Folder")
	created.Name = "Pedestrians"
	created.Parent = Workspace
	folder = created
	return created
end

-- a cara: a boca de sempre ou a do susto, e os olhos arregalados (as peças do corpo do Blender; a reserva não tem). O ladrão rival traz os olhos no modelo dele
local EYES = { Olho = true, Pupila = true, HeadOlho = true, HeadIris = true, HeadPupila = true }
local function eyes(model: Model, k: number)
	local wear = model:FindFirstChild("Wear")
	for _, group in { model, wear } :: { Instance } do
		for _, p in group:GetChildren() do
			if EYES[p.Name] and p:IsA("BasePart") then
				local tall = p:GetAttribute("Tall")
				if type(tall) ~= "number" then
					tall = p.Size.Y
					p:SetAttribute("Tall", tall)
				end
				p.Size = Vector3.new(p.Size.X, (tall :: number) * k, p.Size.Z)
			end
		end
	end
end

-- para os ladrões rivais (StarterPlayerScripts/Rivals), que têm o mesmo corpo: piscar, e o andar do Roblox com "menos movimento" (speed = nil para)
Pedestrians.Eyes = eyes
Pedestrians.Tracks = loadAnim
function Pedestrians.Stride(anim: Anim?, speed: number?)
	if speed then
		local pose, rate = GuardPose.Pick(ANIM, speed, false, anim and anim.pose)
		setPose(anim, pose, rate)
	else
		setPose(anim, nil, 1)
	end
end

function Pedestrians.Face(model: Model, scared: boolean, look: any?) -- look = a ficha de quem é (a dos ladrões rivais; sem ela, o povo da rua)
	local person = (look or LOOK).People[tonumber(model:GetAttribute("Outfit")) or 0]
	if not person then
		return
	end
	local mouth = model:FindFirstChild("Susto")
	if mouth and mouth:IsA("BasePart") then
		mouth.Transparency = if scared then 0 else 1
	end
	for _, name in if person.Wear.Mouth then person.Wear.Mouth else LOOK.Wear.Mouth do
		local p = model:FindFirstChild(name)
		if p and p:IsA("BasePart") then
			p.Transparency = if scared then 1 else 0
		end
	end
	local wear = person.Scream and model:FindFirstChild("Wear")
	local shout = wear and wear:FindFirstChild(person.Scream)
	if shout and shout:IsA("BasePart") then
		local tall = shout:GetAttribute("Tall")
		if type(tall) ~= "number" then
			tall = shout.Size.Y
			shout:SetAttribute("Tall", tall)
		end
		shout.Size = Vector3.new(shout.Size.X, (tall :: number) * (if scared then LOOK.Scare.Mouth else 1), shout.Size.Z)
	end
	eyes(model, if scared then LOOK.Scare.Eyes else 1)
end

local function bodyFor(outfit: number): Model
	for _, b in bodies do
		if b:GetAttribute("Outfit") == outfit then
			return b
		end
	end
	return bodies[(outfit - 1) % #bodies + 1]
end

-- quem entra nesta pista: uma pessoa da zona dela, a que menos aparece agora
local function cast(w: WalkPlan.Walker)
	local used: { [number]: number } = {}
	for _, ped in peds do
		if ped.walker ~= w then
			used[ped.walker.Outfit] = (used[ped.walker.Outfit] or 0) + 1
		end
	end
	w.Outfit = PedRig.Pick(LOOK, lanes[w.Lane].Zone, w.Outfit, used)
end

-- as peças da bola (rótulo Root..., soldadas na raiz): o meio dela é o da peça maior
local function ballOf(model: Model, root: BasePart): { { weld: Weld, offset: CFrame } }
	local found: { { weld: Weld, size: number } } = {}
	local wear = model:FindFirstChild("Wear")
	for _, p in if wear then wear:GetChildren() else {} do
		local weld = p:FindFirstChildOfClass("Weld")
		if p:IsA("BasePart") and weld and weld.Part0 == root then
			table.insert(found, { weld = weld, size = p.Size.X })
		end
	end
	table.sort(found, function(a, b)
		return a.size > b.size
	end)
	local out = {}
	for _, f in found do
		table.insert(out, { weld = f.weld, offset = CFrame.new(found[1].weld.C0.Position):ToObjectSpace(f.weld.C0) })
	end
	return out
end

local function newPed(w: WalkPlan.Walker): Ped
	cast(w)
	local model = bodyFor(w.Outfit):Clone()
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart
	for _, d in model:GetDescendants() do -- a cópia segue sem colisão, consulta nem toque, e só a raiz ancorada
		if d:IsA("BasePart") then
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
			d.Anchored = d == root
		end
	end
	model.Parent = localFolder()
	local x, y, z, yaw = WalkPlan.At(w, lanes[w.Lane])
	local ped: Ped = {
		walker = w,
		model = model,
		root = root,
		lift = (tonumber(model:GetAttribute("HipHeight")) or 2) + root.Size.Y / 2,
		anim = loadAnim(model),
		awake = false,
		person = LOOK.People[tonumber(model:GetAttribute("Outfit")) or w.Outfit] or LOOK.People[1],
		yaw = yaw,
		kind = nil,
		since = 0,
		rate = 1,
		halt = nil,
		mute = false,
		fright = nil,
		scared = false,
		ball = ballOf(model, root),
		nextWave = 0,
		blink = 0,
		open = 0,
	}
	root.CFrame = CFrame.new(x, y + ped.lift, z) * CFrame.Angles(0, yaw, 0)
	return ped
end

local function dropPed(ped: Ped)
	if ped.halt then
		ped.halt()
	end
	ped.model:Destroy()
end

local function wanted(): number
	if player:GetAttribute("LowGfx") ~= true then
		return P.PerPlayer
	end
	return if player:GetAttribute("LowGfxMore") == true then P.LowMore else P.LowGfx
end

-- ninguém vê este pedestre agora?
local function unseen(ped: Ped): boolean
	local cf = view()
	if not cf then
		return true
	end
	local d, look = ped.root.Position - cf.Position, cf.LookVector
	return GfxRules.Unseen(d.X, d.Y, d.Z, look.X, look.Y, look.Z, UNSEEN)
end

-- confere a zona da câmera e os gráficos baixos: os pedestres certos nas pistas certas
local function refresh()
	local at = eye()
	local z = if at then zoneAt(at) else math.max(zone, 0)
	local n = wanted()
	-- gráficos leves: sobrou gente. Ligados à mão, saem na hora (a tela dos Ajustes está na frente); pelo AutoGfx, um por um, do fim da lista (o número
	-- de cada um é o do cachorro dele) e só quando ninguém está vendo
	local wait = player:GetAttribute("LowGfxAuto") == true
	while #peds > n and (not wait or unseen(peds[#peds])) do
		dropPed(table.remove(peds) :: Ped)
	end
	if z == zone and #peds >= n then
		return
	end
	local near = WalkPlan.Near(lanes, z)
	local set: { [number]: boolean } = {}
	local added = {}
	for _, i in near do
		set[i] = true
		if not nearSet[i] then
			table.insert(added, i)
		end
	end
	local seed = WalkPlan.Seed(z)
	local fresh = WalkPlan.Spawn(lanes, near, n, seed, P)
	-- quem ficou longe renasce nas pistas que entraram agora (as da zona vizinha nova); quem não é de lá troca de pessoa no update, um de cada vez
	local spare = WalkPlan.Spawn(lanes, if #added > 0 then added else near, n, seed + 1, P)
	for k = 1, math.min(n, #fresh) do
		local ped = peds[k]
		if ped == nil then
			peds[k] = newPed(fresh[k])
		elseif z ~= zone and not set[ped.walker.Lane] then
			local w = spare[k]
			w.Outfit = ped.walker.Outfit
			ped.walker = w
		end
	end
	while #peds > n and not set[peds[#peds].walker.Lane] do -- mudou de zona: quem ficou na de trás não está mais à vista (sempre do fim da lista)
		dropPed(table.remove(peds) :: Ped)
	end
	zone, nearSet = z, set
end

---------------------------------------------------------------------
-- o jeito de cada um
---------------------------------------------------------------------

local function still(): boolean
	return player:GetAttribute("LessMotion") == true
end

-- o clipe próprio do que o pedestre está fazendo (nil = nenhum: longe, ou com "menos movimento")
local function act(ped: Ped, kind: string?)
	if kind == ped.kind or ped.mute then
		return
	end
	if ped.halt then
		ped.halt()
	end
	ped.kind, ped.halt = kind, nil
	if kind then
		local speed = if kind == "Flee" then P.FleeSpeed else ped.walker.Speed
		ped.since, ped.rate = os.clock(), PedClips.Rate(ped.person, kind, speed)
		ped.halt = BodyAnim.Play(ped.model, PedClips.Name(ped.person.Id, kind), { speed = ped.rate })
		if not ped.halt then
			ped.kind, ped.mute = nil, true
		end
	end
end

-- a bola do craque: rola no pé, sobe na embaixadinha e vai debaixo do braço no susto; longe, fica parada no pé
local function roll(ped: Ped)
	if #ped.ball == 0 then
		return
	end
	local kind, u = "Walk", 0
	if ped.kind then
		local clip = BodyClips.Clips[PedClips.Name(ped.person.Id, ped.kind)]
		kind, u = ped.kind, (os.clock() - ped.since) * ped.rate / clip.Length % 1
	end
	local x, y, z, spin = PedClips.Ball(kind, u)
	local s = ped.person.Scale
	local at = CFrame.new(x * s[2], y * s[1] - ped.lift, z * s[2]) * CFrame.Angles(spin, 0, 0)
	for _, b in ped.ball do
		b.weld.C0 = at * b.offset
	end
end

-- o tchau: para quem passa perto e na frente dele, um por vez na rua
local function greet(ped: Ped, x: number, z: number, now: number)
	local W = LOOK.Wave
	if now < waveAt or now < ped.nextWave or (ped.kind ~= "Walk" and ped.kind ~= "Idle") then
		return
	end
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (root and root:IsA("BasePart")) then
		return
	end
	local dx, dz = root.Position.X - x, root.Position.Z - z
	local far = math.sqrt(dx * dx + dz * dz)
	-- a frente do boneco é -Z: (-sen yaw, -cos yaw)
	if far > W.Range or far < 1 or (-math.sin(ped.yaw) * dx - math.cos(ped.yaw) * dz) / far < 0.35 then
		return
	end
	if BodyAnim.Play(ped.model, PedClips.Name(ped.person.Id, "Wave")) then
		waveAt, ped.nextWave = now + W.Every, now + W.Again
	end
end

local function blink(ped: Ped, now: number)
	local B = LOOK.Blink
	if ped.scared or now < ped.blink then
		return
	end
	if ped.blink > 0 then
		eyes(ped.model, 0.12)
		task.delay(B.Time, function()
			if ped.model.Parent and not ped.scared then
				eyes(ped.model, 1)
			end
		end)
	end
	ped.blink = now + rand(B.Every[1], B.Every[2])
end

-- a boca de quem fala sozinho na mania (PedClips.Mouth); no susto quem manda nela é o Face
local function talk(ped: Ped, now: number)
	local open = 0
	if ped.scared then
		ped.open = 0
		return
	elseif ped.kind == "Idle" then
		local clip = BodyClips.Clips[PedClips.Name(ped.person.Id, "Idle")]
		open = PedClips.Mouth(ped.person.Id, (now - ped.since) * ped.rate / clip.Length % 1)
	end
	if open == ped.open then
		return
	end
	ped.open = open
	local wear = ped.person.Scream and ped.model:FindFirstChild("Wear")
	local mouth = wear and wear:FindFirstChild(ped.person.Scream)
	if mouth and mouth:IsA("BasePart") then
		local tall = mouth:GetAttribute("Tall")
		if type(tall) ~= "number" then
			tall = mouth.Size.Y
			mouth:SetAttribute("Tall", tall)
		end
		mouth.Size = Vector3.new(mouth.Size.X, (tall :: number) * (1 + (LOOK.Talk - 1) * open), mouth.Size.Z)
	end
end

-- vira o corpo aos poucos para `yaw`, pelo lado mais curto
local function face(ped: Ped, yaw: number, step: number)
	local d = (yaw - ped.yaw + math.pi) % (2 * math.pi) - math.pi
	ped.yaw = if math.abs(d) <= step then yaw else ped.yaw + math.sign(d) * step
end

local function update(dt: number)
	local at = eye()
	local range2 = LOOK.Range * LOOK.Range
	local near = if player:GetAttribute("LowGfx") == true then LOOK.NearLow else LOOK.Near
	local calm, now = still(), os.clock()
	local dressed = false
	-- o pé dos pórticos da corrida está na calçada: enquanto eles têm ar, quem passa ali dá a volta por fora
	local race = tonumber(Workspace:GetAttribute("RaceAt"))
	local air = if race then math.min(1, RaceRules.Air(Workspace:GetServerTimeNow(), race, tonumber(Workspace:GetAttribute("RaceEnd")))) else 0
	for k, ped in peds do
		local w = ped.walker
		local lane = lanes[w.Lane]
		if not dressed and ped.person.Zones and not table.find(ped.person.Zones, lane.Zone) then
			dressed = true -- mudou para uma rua que não é a dela (longe da vista): entra outra pessoa no lugar, uma por passo
			dropPed(ped)
			ped = newPed(w)
			peds[k] = ped
		end
		-- o susto: espera a vez, pula no lugar olhando para o alarme e só então corre
		local fright, jumping = ped.fright, false
		if fright then
			fright.wait -= dt
			if fright.wait <= 0 then
				fright.left -= dt
				jumping = fright.left > 0 and ped.awake and not calm
				if not jumping then
					WalkPlan.Flee(w, lane, fright.x, fright.z, P)
					ped.fright = nil
				end
			end
		end
		local x0, _, z0 = WalkPlan.At(w, lane)
		local x, y, z, yaw = WalkPlan.Step(w, lane, if jumping then 0 else dt, rand, P)
		if race then
			z0, z = RaceRules.Detour(x0, z0, air), RaceRules.Detour(x, z, air)
		end
		local away2 = if at then (x - at.X) ^ 2 + (y - at.Y) ^ 2 + (z - at.Z) ^ 2 else 0
		if away2 > range2 then
			if ped.awake then
				ped.awake = false
				setPose(ped.anim, nil, 1)
				act(ped, nil)
			end
		else
			ped.awake = true
			local close = away2 <= near * near and not calm
			if jumping and fright then
				face(ped, math.atan2(x - fright.x, z - fright.z), LOOK.TurnRate * 2 * dt)
			else
				face(ped, yaw, if close then LOOK.TurnRate * dt else math.pi)
			end
			ped.root.CFrame = CFrame.new(x, y + ped.lift, z) * CFrame.Angles(0, ped.yaw, 0)
			local speed = math.sqrt((x - x0) ^ 2 + (z - z0) ^ 2) / dt
			local pose, rate = GuardPose.Pick(ANIM, speed, false, ped.anim and ped.anim.pose)
			setPose(ped.anim, pose, rate)
			local scared = jumping or w.FleeLeft > 0
			if scared ~= ped.scared then
				ped.scared = scared
				Pedestrians.Face(ped.model, scared)
			end
			act(ped, if not close then nil elseif jumping then "Scare" elseif w.FleeLeft > 0 then "Flee" elseif w.Wait > 0 then "Idle" else "Walk")
			roll(ped)
			talk(ped, now)
			if close then
				greet(ped, x, z, now)
				blink(ped, now)
			end
		end
	end
end

local function stop()
	if conn then
		conn:Disconnect()
		conn = nil
	end
	for _, ped in peds do
		pcall(dropPed, ped)
	end
	table.clear(peds)
	if folder then
		folder:Destroy()
		folder = nil
	end
end

---------------------------------------------------------------------
-- alarme
---------------------------------------------------------------------

-- de onde se foge: a porta da frente da loja do alarme (a peça Alarm é filha do Model da loja); sem porta, a própria peça
local function fleeOrigin(at: any): Vector3?
	if typeof(at) == "Vector3" then
		return at
	end
	if typeof(at) ~= "Instance" or not at:IsA("BasePart") then
		return nil
	end
	local shop = at:FindFirstAncestorWhichIsA("Model")
	local door = shop and shop:FindFirstChild("FrontDoor")
	local center = door and door:FindFirstChild("Center")
	return if center and center:IsA("BasePart") then center.Position else at.Position
end

function Pedestrians.Siren(at: any)
	local origin = fleeOrigin(at)
	if not origin then
		return
	end
	for _, ped in peds do
		local lane = lanes[ped.walker.Lane]
		local x, _, z = WalkPlan.At(ped.walker, lane)
		local away = math.sqrt((x - origin.X) ^ 2 + (z - origin.Z) ^ 2)
		if away <= P.FleeRadius then
			if ped.awake and not ped.fright and ped.walker.FleeLeft <= 0 and not still() then
				ped.fright = { wait = away / LOOK.Scare.Speed, left = LOOK.Scare.Time, x = origin.X, z = origin.Z }
			elseif not ped.fright then
				WalkPlan.Flee(ped.walker, lane, origin.X, origin.Z, P)
			end
		end
	end
end

-- Task 35 (os bichos dos pedestres, StarterPlayerScripts/Critters): cada pedestre de agora, só para ler. id é a vaga dele (fixa
-- enquanto ele existe; ao mudar de zona, quem renasce em outra pista fica na mesma vaga), walker e lane são os do WalkPlan (não
-- mude), awake diz se ele anda na tela (perto da câmera), model é o boneco dele, acting diz se um clipe próprio está tocando (o Crowd só põe o
-- Panic por cima da corrida de quem não tem) e scared, se ele levou o susto (pulando ou já correndo)
function Pedestrians.Each(fn: (number, WalkPlan.Walker, WalkPlan.Lane, boolean, Model, boolean, boolean) -> ())
	for k, ped in peds do
		fn(k, ped.walker, lanes[ped.walker.Lane], ped.awake, ped.model, ped.kind ~= nil, ped.scared)
	end
end

---------------------------------------------------------------------
-- o laço
---------------------------------------------------------------------

function Pedestrians.Start()
	if started then
		return
	end
	started = true
	bodies = loadBodies()
	if #bodies == 0 then
		return -- sem corpos: sem pedestres, em silêncio
	end
	lanes = readLanes()
	if #lanes == 0 then
		return
	end
	task.spawn(function()
		local remotes = ReplicatedStorage:WaitForChild("Remotes", 30)
		local effect = remotes and remotes:WaitForChild("Effect", 30)
		if effect and (effect:IsA("UnreliableRemoteEvent") or effect:IsA("RemoteEvent")) then
			(effect :: any).OnClientEvent:Connect(function(name: any, at: any, extra: any)
				local stopping = type(extra) == "table" and (extra.stop == true or extra.on == false)
				if name == "Siren" and not stopping then
					pcall(Pedestrians.Siren, at)
				end
			end)
		end
	end)
	local acc, since = 0, CHECK_EVERY
	conn = RunService.Heartbeat:Connect(function(frame: number)
		acc += frame
		if acc < TICK then
			return
		end
		local dt = math.min(acc, MAX_STEP)
		acc = 0
		local ok, err = pcall(function()
			since += dt
			if since >= CHECK_EVERY then
				since = 0
				refresh()
			end
			update(dt)
		end)
		if not ok then
			warn("[Pedestrians] parou:", err)
			stop()
		end
	end)
end

return Pedestrians
