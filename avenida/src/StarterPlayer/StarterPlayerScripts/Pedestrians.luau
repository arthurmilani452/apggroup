--[[
	Pedestrians (ModuleScript em StarterPlayer > StarterPlayerScripts): gente andando nas calçadas e na praça (Task 34, spec
	A.5), só na tela de cada jogador. Puro enfeite: nada colide, entra em consulta ou dispara toque, e o servidor nem sabe deles
	(não mexem no jogo, nos seguranças nem na polícia).
	  • Pedestrians.Start()      espera os corpos e liga o laço (o ClientMain chama, num pcall)
	  • Pedestrians.Siren(at)    o alarme de uma loja (Remotes.Effect "Siren", `at` = a peça Alarm): quem está a até
	                             Config.Pedestrians.FleeRadius da porta da frente dessa loja corre para longe
	  • Pedestrians.Each(fn)     só para ler (Task 35, os cachorros e gatos do Critters; o Crowd): fn(id, walker, lane, awake, model)
	                             para cada pedestre de agora
	Como funciona:
	  - os corpos são os R15 que o servidor monta (ServerScriptService/Game/PedestrianBodies) em ReplicatedStorage.PedestrianBodies;
	    sem a pasta em Config.PedestrianLook.BodyWait s, nenhum pedestre, em silêncio. A pasta aparece com o primeiro corpo pronto:
	    a tela espera mais BodyWait s pelos outros (até o Count, ou o Ready do servidor) e segue com os que chegaram;
	  - as pistas são as peças fantasmas Lane do Workspace.Map.Walkways (o gerador, world.build_walkways); as contas (pistas,
	    sorteio, passo, fuga) são do Shared/WalkPlan (testado no Lune);
	  - Config.Pedestrians.PerPlayer pedestres (LowGfx com "gráficos baixos", o atributo LowGfx do jogador) nas pistas de
	    WalkPlan.Near da zona onde a câmera está (Workspace.Zones; fora delas, a praça): ao mudar de zona, quem ainda está
	    perto fica e os outros renascem nas pistas que entraram agora (longe da vista);
	  - um laço só (RunService.Heartbeat) a 30 passos por segundo move todos pelo CFrame da HumanoidRootPart ancorada e escolhe
	    a animação pelo GuardPose (parado Idle, andando Walk, correndo Run, as do Config.Animations.Guard) no Animator do
	    AnimationController; a mais de Config.PedestrianLook.Range studs da câmera o boneco fica parado e sem animação;
	  - o laço roda num pcall: um erro avisa uma vez, tira os pedestres e não derruba nada da tela.
	A peça Alarm fica no telhado, no fundo da loja (a ~70 studs da calçada nas lojas grandes da Task 16c): a fuga conta a
	distância da porta da frente (FrontDoor.Center da loja dela), que é o que quem está na calçada vê.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local GuardPose = require(Shared:WaitForChild("GuardPose"))
local WalkPlan = require(Shared:WaitForChild("WalkPlan"))

local Pedestrians = {}

local P = Config.Pedestrians
local LOOK = Config.PedestrianLook
local ANIM = Config.Animations.Guard
local TICK = 1 / 30 -- 30 passos por segundo
local MAX_STEP = 0.25 -- um quadro muito longo (a tela travou) anda no máximo isto (s)
local CHECK_EVERY = 0.5 -- de quanto em quanto tempo confere a zona e os gráficos baixos (s)
local POSES = { "Idle", "Walk", "Run" }

local player = Players.LocalPlayer

type Anim = { tracks: { [string]: AnimationTrack }, pose: string?, rate: number }
type Ped = { walker: WalkPlan.Walker, model: Model, root: BasePart, lift: number, anim: Anim?, awake: boolean }

local lanes: { WalkPlan.Lane } = {}
local bodies: { Model } = {}
local peds: { Ped } = {}
local nearSet: { [number]: boolean } = {}
local zone = -1
local folder: Folder? = nil
local conn: RBXScriptConnection? = nil
local rng = Random.new()
local started = false

local function rand(a: number, b: number): number
	return rng:NextNumber(a, b)
end

---------------------------------------------------------------------
-- corpos e pistas
---------------------------------------------------------------------

-- os corpos do servidor (em ordem de roupa); {} se a pasta não aparecer em BodyWait s. A pasta aparece com o primeiro corpo
-- pronto (num servidor novo, o resto ainda está montando): espera mais BodyWait s até ter Count corpos (o servidor baixa o Count
-- para os que montou quando acaba) ou o Ready, e segue com os que chegaram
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

local function eye(): Vector3?
	local camera = Workspace.CurrentCamera
	return if camera then camera.CFrame.Position else nil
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

local function newPed(w: WalkPlan.Walker): Ped
	local body = bodies[(w.Outfit - 1) % #bodies + 1]
	for _, b in bodies do
		if b:GetAttribute("Outfit") == w.Outfit then
			body = b
			break
		end
	end
	local model = body:Clone()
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
	local ped: Ped = {
		walker = w,
		model = model,
		root = root,
		lift = (tonumber(model:GetAttribute("HipHeight")) or 2) + root.Size.Y / 2,
		anim = loadAnim(model),
		awake = false,
	}
	local x, y, z, yaw = WalkPlan.At(w, lanes[w.Lane])
	root.CFrame = CFrame.new(x, y + ped.lift, z) * CFrame.Angles(0, yaw, 0)
	return ped
end

local function dropPed(ped: Ped)
	ped.model:Destroy()
end

local function wanted(): number
	return if player:GetAttribute("LowGfx") == true then P.LowGfx else P.PerPlayer
end

-- confere a zona da câmera e os gráficos baixos: os pedestres certos nas pistas certas
local function refresh()
	local at = eye()
	local z = if at then zoneAt(at) else math.max(zone, 0)
	local n = wanted()
	if z == zone and n == #peds then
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
	-- quem ficou longe renasce nas pistas que entraram agora (as da zona vizinha nova), com a mesma roupa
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
	for k = #peds, n + 1, -1 do
		dropPed(table.remove(peds, k) :: Ped)
	end
	zone, nearSet = z, set
end

local function update(dt: number)
	local at = eye()
	local range2 = LOOK.Range * LOOK.Range
	for _, ped in peds do
		local w = ped.walker
		local lane = lanes[w.Lane]
		local x0, _, z0 = WalkPlan.At(w, lane)
		local x, y, z, yaw = WalkPlan.Step(w, lane, dt, rand, P)
		local far = at ~= nil and (x - at.X) ^ 2 + (y - at.Y) ^ 2 + (z - at.Z) ^ 2 > range2
		if far then
			if ped.awake then
				ped.awake = false
				setPose(ped.anim, nil, 1)
			end
		else
			ped.awake = true
			ped.root.CFrame = CFrame.new(x, y + ped.lift, z) * CFrame.Angles(0, yaw, 0)
			local speed = math.sqrt((x - x0) ^ 2 + (z - z0) ^ 2) / dt
			local pose, rate = GuardPose.Pick(ANIM, speed, false, ped.anim and ped.anim.pose)
			setPose(ped.anim, pose, rate)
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
	local r2 = P.FleeRadius * P.FleeRadius
	for _, ped in peds do
		local lane = lanes[ped.walker.Lane]
		local x, _, z = WalkPlan.At(ped.walker, lane)
		if (x - origin.X) ^ 2 + (z - origin.Z) ^ 2 <= r2 then
			WalkPlan.Flee(ped.walker, lane, origin.X, origin.Z, P)
		end
	end
end

-- Task 35 (os bichos dos pedestres, StarterPlayerScripts/Critters): cada pedestre de agora, só para ler. id é a vaga dele (fixa
-- enquanto ele existe; ao mudar de zona, quem renasce em outra pista fica na mesma vaga), walker e lane são os do WalkPlan (não
-- mude), awake diz se ele anda na tela (perto da câmera) e model é o boneco dele (o Crowd toca o clipe Panic por cima da corrida)
function Pedestrians.Each(fn: (number, WalkPlan.Walker, WalkPlan.Lane, boolean, Model) -> ())
	for k, ped in peds do
		fn(k, ped.walker, lanes[ped.walker.Lane], ped.awake, ped.model)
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
