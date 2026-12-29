--[[
	Police: policiais a pé nas calçadas das zonas 2 a 6 (parte C, Task 4; plano 2026-12-18-avenida-fase3-parteC-policia).
	- Um modelo por policial, Workspace.Police.Officer_<zona>_<n>, com IsGuard (contorno vermelho, combate e efeitos como o
	  segurança), IsPolice, Kind = "Policial", Zone, Health, Knocked e Chasing. Quantos: Config.Police.PerZone, no máximo Max.
	  Nenhum na zona 1 (a do tutorial), na praça ou nas bases (PoliceRules.Safe). O corpo é o do GuardBody.
	- Um laço só (a cada Config.GuardAI.Tick) cuida de todos: o mesmo do Guards em espírito, sem PathfindingService a cada
	  passo (o caminho só entra quando o policial trava).
	- Patrulha: anda de ponta a ponta das pistas das calçadas da zona (Map.Walkways, WalkPlan.Lanes), com a pausa
	  Config.GuardAI.PatrolPause. Dormir (C-5): sem jogador na zona nem nas vizinhas, volta ao posto (Workspace.Police.Post_<zona>;
	  sem ele, o meio da pista da zona) e fica parado, sem gastar o laço; confere a cada Config.Police.WakeCheck s.
	- Alvo: a cada passo, PoliceRules.Pick. Persegue na velocidade da zona e bate com Damage a cada Cooldown no alcance do
	  cassetete, Config.Police.Reach (Combat.DamagePlayer(alvo, Damage da zona, nil, "police")). Desiste pelo PoliceRules.GiveUp (sem chegar a
	  Near do alvo por GiveUpAfter s) ou quando o alvo deixa de ser alvo (lugar seguro, outra zona, nocaute); volta à pista mais perto.
	- Golpe do jogador (Combat.DamageGuard -> Police.OnHit): quem bateu vira o alvo, mesmo no meio de outra perseguição.
	- Nocaute: fora da briga por Config.Police.DownTime s. Sentado e tonto (Dizzy), depois levanta ali mesmo e volta para o posto a pé (atributo Back); no fim do
	  tempo volta a valer, de vida cheia, onde estiver.
	- Dentro de uma loja sem nada a fazer (a perseguição, o alarme ou o tombo acabou lá): sai a pé, e a porta fechada ele empurra por dentro (leaveShop). De um
	  canto sem saída, depois de Config.Police.Astray s, vai direto para o posto (strayed).
	- Alarme (Shops.AlarmOn) de uma loja de zona com polícia: os do PoliceRules.Reinforce correm até a porta da loja (AlarmShop);
	  acabado o alarme, voltam para a pista. O HeldBy do caixa e dos itens diz quem segura (Person.Holding).
	- Chased: a cada passo, Chase.Report("police", quem algum policial persegue); nunca inclui quem já saiu do jogo.
	- O bote, o cerco, as falas e o bufar de quem desiste são do PoliceActs, que este módulo chama em poucos pontos (dive, fell, act...).
	- A viatura que fecha a rua numa perseguição longa é do PoliceCar, chamado no fim de cada passo.
	- O labirinto do Bairro Nobre é do Maze: a cerca tapa a vista, o golpe e o bote (clearLine), o caminho passa pelos corredores (moveToward) e quem
	  perde a pessoa de vista procura (Maze.Hunt) e desiste antes.
	Violência Leve: cassetete, o Humanoid nunca morre.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Crew = require(ReplicatedStorage.Shared.Crew)
local GuardPose = require(ReplicatedStorage.Shared.GuardPose)
local PoliceDress = require(ReplicatedStorage.Shared.PoliceDress)
local PoliceMoves = require(ReplicatedStorage.Shared.PoliceMoves)
local PoliceRules = require(ReplicatedStorage.Shared.PoliceRules)
local ShopBook = require(ReplicatedStorage.Shared.ShopBook)
local WalkPlan = require(ReplicatedStorage.Shared.WalkPlan)
local BeastBody = require(script.Parent.BeastBody)
local GuardBody = require(script.Parent.GuardBody)
local Chase = require(script.Parent.Chase)
local PoliceActs = require(script.Parent.PoliceActs)
local PoliceCar = require(script.Parent.PoliceCar)
local Route = require(script.Parent.Route)
local Registry = require(script.Parent.Registry)

local Police = {}

-- só para os testes ao vivo: de onde vêm os jogadores (nil = Players:GetPlayers(); jogadores falsos são tabelas)
Police.Source = nil :: (() -> { any })?

local P = Config.Police
local AI = Config.GuardAI
local MOVED = 24 -- entre dois passos da IA ninguém anda tanto (studs): foi posto noutro lugar
local PATROL_MULT = 0.5 -- a patrulha anda na metade da velocidade da zona, e no máximo a P.Patrol; a perseguição, na da zona

type Lane = { A: Vector3, B: Vector3 }

type Officer = {
	id: string, -- o nome do modelo
	model: Model,
	root: BasePart,
	humanoid: Humanoid,
	zone: number,
	n: number, -- o número dentro da zona (o nome do modelo; para refazer o policial perdido)
	post: Vector3,
	spawnCF: CFrame,
	knocked: boolean,
	downUntil: number,
	sitUntil: number, -- (nocauteado) sentado e tonto até aqui
	back: number?, -- (nocauteado) levantou: volta a pé a partir daqui
	gloat: number?, -- derrubou alguém: comemora até aqui (o boneco feito no Blender; atributo Gloat)
	slipUntil: number?, -- escorregou na casca de banana: caído até aqui
	targetId: number?, -- UserId de quem persegue
	attackerId: number?,
	attackerUntil: number,
	ignored: { [number]: number }, -- UserId -> até quando não escolhe de novo (depois de desistir)
	lastNear: number,
	nextAttack: number,
	alarmShop: string?,
	lane: Lane?, -- a pista em que patrulha (de ponta a ponta, sem trocar para a outra calçada)
	homeLane: Lane?, -- a pista de casa, a mais perto do posto: depois de perseguir ou de correr ao alarme, volta para ela
	pushUntil: number, -- empurrando a porta da frente da loja: parado até aqui
	goal: Vector3?,
	goalSince: number,
	pauseUntil: number,
	wasBusy: boolean, -- vinha de perseguição ou de alarme (volta para a pista mais perto)
	astray: number?, -- sem nada a fazer e fora da rua desde aqui
	trail: { Vector3 }, -- fora da rua: por onde ele entrou (Route.Mark)
	snags: number, -- fora da rua: quantas vezes travou no caminho
	rested: boolean, -- parado no posto, dormindo
	data: PoliceRules.Officer, -- o que o PoliceRules.Pick lê (reaproveitado a cada passo)
	waypoints: { PathWaypoint }?,
	wpIndex: number,
	pathGoal: Vector3?,
	pathBusy: boolean,
	nextPath: number,
	lastPos: Vector3,
	lastMoveAt: number,
	lastStepAt: number,
	stuck: boolean,
	anim: GuardBody.Anim?,
	-- do PoliceActs
	who: string, -- o jeito dele (Config.Police.Crew): o corpo e as falas
	chaseSince: number?, -- desde quando persegue o alvo de agora
	dive: any?, -- no meio de um bote: quem manda nele é o PoliceActs
	diveRest: number?,
	fell: number?, -- caiu do bote correndo atrás desta pessoa (UserId): ela continua perseguida
	act: string?,
	pantUntil: number?,
	nextSay: number?,
	shown: number?, -- o Target que a tela já sabe
}

local rng = Random.new()
local officers: { [Model]: Officer } = {}
local laneByZone: { [number]: { Lane } } = {}
local chasedNow: { [any]: boolean } = {}
local folder: Folder
local count = 0 -- quantos já nasceram (tom de pele e teto Max)
local awakeZones: { [number]: boolean } = {}
local nextWake = 0
local shopList: { { id: string, model: Model, zone: number } }? = nil
local alarmTracked: { [string]: boolean } = {}

---------------------------------------------------------------------
-- Utilidades
---------------------------------------------------------------------

local function allPlayers(): { any }
	local source = Police.Source
	if source then
		return source()
	end
	return Players:GetPlayers()
end

local function effect(name: string, at: Vector3 | Instance, extra: { [string]: any }?)
	if Registry.Remotes then
		Registry.Remotes.Effect:FireAllClients(name, at, extra)
	end
end

local function rootOf(player: any): BasePart?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

local function flat(v: Vector3): Vector3
	return Vector3.new(v.X, 0, v.Z)
end

local function flatDist(a: Vector3, b: Vector3): number
	return (flat(a) - flat(b)).Magnitude
end

-- raycast que ignora os policiais, os seguranças, os personagens e peças sem colisão; true = caminho livre até `to`
local function clearLine(from: Vector3, to: Vector3, allow: Instance?): boolean
	local maze = Registry.Maze
	if maze and not maze.Clear(from, to) then
		return false -- tem uma cerca viva no meio, mesmo a que a pessoa atravessa
	end
	local ignore: { Instance } = { folder }
	local guards = Workspace:FindFirstChild("Guards")
	if guards then
		table.insert(ignore, guards)
	end
	for _, p in allPlayers() do
		if p.Character and p.Character ~= allow then
			table.insert(ignore, p.Character)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true
	params.IgnoreWater = true
	local delta = to - from
	local result = Workspace:Raycast(from, delta, params)
	if result == nil then
		return true
	end
	if allow and result.Instance:IsDescendantOf(allow) then
		return true
	end
	return result.Distance >= delta.Magnitude - 1.5
end

---------------------------------------------------------------------
-- Pistas e postos
---------------------------------------------------------------------

local function readLanes()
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
			})
		end
	end
	for _, lane in WalkPlan.Lanes(parts) do
		local list = laneByZone[lane.Zone]
		if not list then
			list = {}
			laneByZone[lane.Zone] = list
		end
		table.insert(list, { A = Vector3.new(lane.A[1], lane.A[2], lane.A[3]), B = Vector3.new(lane.B[1], lane.B[2], lane.B[3]) })
	end
end

-- ponto da pista mais perto de `pos`
local function closestOnLane(lane: Lane, pos: Vector3): Vector3
	local ab = lane.B - lane.A
	local t = math.clamp((pos - lane.A):Dot(ab) / math.max(ab:Dot(ab), 1e-6), 0, 1)
	return lane.A + ab * t
end

-- ponto mais perto de `pos` em alguma pista da zona: (pista, ponto)
local function nearestLane(zone: number, pos: Vector3): (Lane?, Vector3?)
	local best, bestPoint, bestD = nil, nil, math.huge
	for _, lane in laneByZone[zone] or {} do
		local point = closestOnLane(lane, pos)
		local d = flatDist(point, pos)
		if d < bestD then
			best, bestPoint, bestD = lane, point, d
		end
	end
	return best, bestPoint
end

-- o posto da zona (Workspace.Police.Post_<zona>); sem ele, o meio da primeira pista da zona
local function postOf(zone: number): (Vector3?, Vector3?)
	local lanes = laneByZone[zone]
	local post = folder:FindFirstChild("Post_" .. zone)
	local at: Vector3? = nil
	if post and post:IsA("BasePart") then
		at = Vector3.new(post.Position.X, post.Position.Y - post.Size.Y / 2, post.Position.Z)
	elseif lanes and lanes[1] then
		at = (lanes[1].A + lanes[1].B) / 2
	end
	if not at then
		return nil, nil
	end
	local lane = nearestLane(zone, at)
	local dir = if lane then (lane.B - lane.A) else Vector3.new(1, 0, 0)
	return at, if dir.Magnitude > 0.1 then flat(dir).Unit else Vector3.new(1, 0, 0)
end

---------------------------------------------------------------------
-- Corpo
---------------------------------------------------------------------

-- as pernas de quem ele persegue (o Economy escreve no personagem)
local function legsOf(player: any): number?
	local character = player.Character
	local legs = character and character:GetAttribute("Legs")
	return if type(legs) == "number" then legs else nil
end

local function patrolSpeed(zone: number): number
	return math.min(P.Patrol, PoliceRules.Speed(zone) * PATROL_MULT)
end

local function giveToServer(root: BasePart)
	pcall(function()
		root:SetNetworkOwner(nil) -- só vale com a peça solta (não ancorada)
	end)
end

local function spawnOfficer(zone: number, n: number)
	local at, dir = postOf(zone)
	if not at or not dir then
		warn("[Police] zona " .. zone .. " sem posto nem pista: sem policial")
		return
	end
	local pos = at + dir * (3 * (n - 1))
	local cf = CFrame.lookAt(pos, pos + dir)
	local id = ("Officer_%d_%d"):format(zone, n)
	count += 1
	local who = PoliceMoves.Crew(zone, n)
	local model = GuardBody.Build(id, if Config.GuardLook.Kinds[who] then who else "Policial", count, nil, PoliceDress.Rank(Config, zone), BeastBody.Here(zone, n))
	local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	local root = model.PrimaryPart :: BasePart
	humanoid.MaxHealth = math.huge -- Violência Leve: o Humanoid nunca morre; a vida é o atributo Health
	humanoid.Health = math.huge
	humanoid.BreakJointsOnDeath = false
	humanoid.RequiresNeck = false
	humanoid.WalkSpeed = patrolSpeed(zone)
	humanoid.NameDisplayDistance = 0
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	model:SetAttribute("IsGuard", true)
	model:SetAttribute("IsPolice", true)
	model:SetAttribute("Kind", "Policial")
	model:SetAttribute("Who", who)
	model:SetAttribute("Zone", zone)
	model:SetAttribute("Health", PoliceRules.Health(zone))
	model:SetAttribute("MaxHealth", PoliceRules.Health(zone))
	model:SetAttribute("Knocked", false)
	model:SetAttribute("Chasing", false)
	for _, state in { Enum.HumanoidStateType.Seated, Enum.HumanoidStateType.FallingDown, Enum.HumanoidStateType.Ragdoll, Enum.HumanoidStateType.Climbing } do
		humanoid:SetStateEnabled(state, false)
	end
	cf = GuardBody.Place(model, cf)
	model.Parent = folder
	giveToServer(root)
	local okAnim, anim = pcall(GuardBody.LoadAnim, model) -- precisa estar no Workspace
	if not okAnim then
		warn("[Police] animações de " .. id .. " falharam:", anim)
	end
	local now = os.clock()
	officers[model] = {
		id = id,
		model = model,
		root = root,
		humanoid = humanoid,
		zone = zone,
		n = n,
		post = cf.Position,
		spawnCF = cf,
		knocked = false,
		downUntil = 0,
		sitUntil = 0,
		back = nil,
		gloat = nil,
		targetId = nil,
		attackerId = nil,
		attackerUntil = 0,
		ignored = {},
		lastNear = now,
		nextAttack = 0,
		alarmShop = nil,
		lane = nearestLane(zone, cf.Position),
		homeLane = nearestLane(zone, cf.Position),
		pushUntil = 0,
		goal = nil,
		goalSince = now,
		pauseUntil = 0,
		wasBusy = false,
		trail = {},
		snags = 0,
		rested = false,
		data = { Zone = zone, X = cf.X, Z = cf.Z, AttackerUntil = 0 },
		waypoints = nil,
		wpIndex = 1,
		pathGoal = nil,
		pathBusy = false,
		nextPath = 0,
		lastPos = root.Position,
		lastMoveAt = now,
		lastStepAt = 0,
		stuck = false,
		anim = if okAnim then anim else nil,
		who = who,
	}
end

---------------------------------------------------------------------
-- Nocaute e volta
---------------------------------------------------------------------

local function dropTarget(o: Officer)
	o.targetId = nil
	o.waypoints = nil
	o.stuck, o.snags, o.nextPath, o.lastStepAt = false, 0, 0, 0 -- a volta começa do zero: se travou atrás da pessoa, não conta
	o.model:SetAttribute("Chasing", false)
	if Registry.Maze then
		Registry.Maze.Forget(o)
	end
end

local function knockOfficer(o: Officer)
	if o.knocked then
		return
	end
	local now = os.clock()
	o.knocked = true
	o.back, o.gloat = nil, nil
	o.model:SetAttribute("Gloat", nil)
	o.sitUntil = now + Crew.Down(AI.Back, P.DownTime)
	o.slipUntil = nil
	PoliceActs.Stop(o)
	o.attackerId = nil
	o.alarmShop = nil
	o.goal, o.astray = nil, nil
	dropTarget(o)
	o.downUntil = now + P.DownTime
	o.model:SetAttribute("Knocked", true)
	GuardBody.SetPose(o.anim, nil, 1)
	o.humanoid:MoveTo(o.root.Position)
	o.root.AssemblyLinearVelocity = Vector3.zero
	o.root.Anchored = true
	effect("Dizzy", o.model, { seconds = o.downUntil - now })
end

-- no chão, ancorado por `seconds`: a casca de banana e o bote que acabou
local function layDown(o: Officer, seconds: number)
	o.slipUntil = os.clock() + seconds
	GuardBody.SetPose(o.anim, nil, 1)
	o.humanoid:MoveTo(o.root.Position)
	o.root.AssemblyLinearVelocity = Vector3.zero
	o.root.Anchored = true
end

-- escorregou na casca de banana: ancorado por `seconds`, sem andar nem bater; depois volta ao que fazia (o alvo fica)
function Police.Slip(model: Model, seconds: number): boolean
	local o = officers[model]
	if not o or o.knocked or o.slipUntil then
		return false
	end
	PoliceActs.Stop(o)
	o.gloat = nil
	o.model:SetAttribute("Gloat", nil)
	layDown(o, seconds)
	return true
end

local function getUp(o: Officer, now: number)
	o.slipUntil = nil
	PoliceActs.Stop(o)
	o.root.Anchored = false
	giveToServer(o.root)
	o.waypoints = nil
	o.lastPos = o.root.Position
	o.lastMoveAt = now
end

-- nocauteado, depois do tempo de ficar sentado: levanta ali mesmo e volta para o posto a pé (walkBack), tonto e fora da briga (Knocked continua ligado)
local function rise(o: Officer, now: number)
	o.back = now + AI.Back.Up
	o.root.AssemblyLinearVelocity = Vector3.zero
	getUp(o, now)
	o.model:SetAttribute("Back", true)
end

-- acabou o tempo: vale de novo, com a vida cheia, onde estiver. lost = caiu do mundo ou foi parar longe: direto para o posto
local function recoverOfficer(o: Officer, lost: boolean?)
	o.model:SetAttribute("Health", PoliceRules.Health(o.zone))
	if lost or not o.back then
		o.model:PivotTo(o.spawnCF)
	else
		o.wasBusy = true -- no meio do caminho: vai para a pista mais perto
	end
	o.root.AssemblyLinearVelocity = Vector3.zero
	o.root.Anchored = false
	giveToServer(o.root)
	o.knocked = false
	o.back = nil
	o.rested = false
	o.lastPos = o.root.Position
	o.lastMoveAt = os.clock()
	o.model:SetAttribute("Back", nil)
	o.model:SetAttribute("Knocked", false)
end

local function inTutorial(player: any): boolean
	local step = player:GetAttribute("Tutorial")
	return type(step) ~= "number" or step <= Config.Tutorial.Steps -- ainda sem o atributo: carregando, conta como tutorial
end

-- o agressor pode ser perseguido por este policial? As mesmas condições do PoliceRules.Pick (zona dele, fora de lugar seguro,
-- fora do tutorial, de pé). Quem não pode (na praça, em outra zona) não vira o alvo: soltar o alvo de antes só renovaria a
-- paciência da perseguição a cada golpe.
local function canChase(o: Officer, attacker: any): boolean
	local root = rootOf(attacker)
	local character = attacker.Character
	if not root or not character or inTutorial(attacker) or character:GetAttribute("Knocked") == true then
		return false
	end
	local pos = root.Position
	return not PoliceRules.Safe(pos.X, pos.Z) and PoliceRules.ZoneAt(pos.X, pos.Z) == o.zone
end

-- Combat avisa: o policial apanhou (a vida já foi baixada). Quem bateu vira o alvo, mesmo no meio de outra perseguição.
function Police.OnHit(model: Model, attacker: Player?)
	local o = officers[model]
	if not o or o.knocked then
		return
	end
	if attacker and attacker.Parent then
		local now = os.clock()
		o.attackerId = attacker.UserId
		o.attackerUntil = now + AI.AttackerMemory
		o.ignored[attacker.UserId] = nil
		o.rested = false
		if Registry.Maze then
			Registry.Maze.Forget(o) -- perdido no labirinto, agora sabe de onde veio
		end
		if canChase(o, attacker) then
			o.targetId = nil -- o PoliceRules.Pick guarda o alvo que ainda vale: soltar para o agressor passar na frente
			o.waypoints = nil
		end
	end
	local health = model:GetAttribute("Health")
	if type(health) == "number" and health <= 0 then
		knockOfficer(o)
	end
end

---------------------------------------------------------------------
-- Movimento
---------------------------------------------------------------------

local function computePathAsync(o: Officer, goal: Vector3)
	o.pathBusy = true
	task.spawn(function()
		local leap = o.targetId ~= nil or o.alarmShop ~= nil
		local back = if leap then nil else Route.Back(o.trail, o.root.Position)
		local ok, waypoints = true, back
		if back == nil or o.snags % 2 == 0 then -- (travou no caminho do Roblox: por onde veio; travou de novo: tenta o outro)
			local at = o.root.Position
			local _, near = nearestLane(o.zone, at) -- de dentro de uma loja, a calçada em frente: a ponta da pista pode ser longe demais para o Roblox
			ok, waypoints = pcall(Route.Find, at, goal, leap, clearLine, back, if math.abs(at.Z) > P.Cut.Street and math.abs(goal.Z) <= P.Cut.Street then near else nil)
		end
		o.pathBusy = false
		if ok and o.model.Parent and (o.back or not o.knocked) then -- (nocauteado que já levantou volta a pé)
			o.waypoints = waypoints
			o.wpIndex = 2
			o.pathGoal = goal
		end
	end)
end

local function stand(o: Officer)
	o.humanoid:MoveTo(o.root.Position)
end

-- a porta da frente fechada da loja do alarme entre ele e `goal`: empurra (ShopDoors.PushFor abre) e fica parado pelo tempo
-- devolvido, como o segurança. true = parado agora. Sem o ShopDoors (ou sem porta no caminho), false e nada muda.
local function pushDoor(o: Officer, shopId: string, goal: Vector3, now: number): boolean
	if now < o.pushUntil then
		stand(o)
		return true
	end
	local doors = Registry.ShopDoors
	if doors == nil or not doors.Blocks(shopId, o.root.Position, goal) then
		return false
	end
	local waitFor = doors.PushFor(shopId, o.root.Position)
	if waitFor <= 0 then
		return false
	end
	o.pushUntil = now + waitFor
	o.waypoints = nil
	stand(o)
	return true
end

-- de dentro de uma loja para a rua, com a porta fechada: empurra, como qualquer um que sai (entrar assim, só com o alarme: pushDoor)
local function leaveShop(o: Officer, goal: Vector3, now: number): boolean
	local at, to = o.root.Position.Z, goal.Z
	if math.abs(at) <= P.Cut.Street or (at * to > 0 and math.abs(to) >= math.abs(at)) then
		return false -- na rua, ou indo mais para dentro
	end
	for _, shop in shopList or {} do
		if pushDoor(o, shop.id, goal, now) then
			return true
		end
	end
	return false
end

-- direto até o alvo (a pista da calçada e a rua em linha reta; no labirinto, pelos corredores); pede o caminho (Route) quando trava de verdade e, sem
-- ninguém para pegar, assim que está dentro de uma loja: sai pela porta, sem bater na parede antes
local function moveToward(o: Officer, goal: Vector3, now: number)
	local pos = o.root.Position
	if flatDist(pos, goal) < 2 or leaveShop(o, goal, now) then
		return
	end
	local far, gap = goal, false
	if Registry.Maze then
		goal = Registry.Maze.Way(pos, goal)
	end
	if Registry.ShopDoors then
		local at = Registry.ShopDoors.Way(pos, goal, o.targetId ~= nil)
		gap, goal = at ~= goal, at
	end
	local leaving = goal == far and o.targetId == nil and math.abs(pos.Z) > P.Cut.Street
	if now - o.lastStepAt > AI.Tick * 3 then
		o.lastPos = pos -- estava parado: o relógio de "travado" começa agora
		o.lastMoveAt = now
		o.lastStepAt = now
	end
	GuardBody.Walked(o.model, o.root, now - o.lastStepAt)
	o.lastStepAt = now
	if now - o.lastMoveAt >= AI.StuckTime then
		if (pos - o.lastPos).Magnitude < 1 then
			o.humanoid.Jump = true
			o.stuck = true
			o.snags += 1
			o.nextPath = 0
			o.waypoints = nil
		end
		o.lastPos = pos
		o.lastMoveAt = now
	end
	if gap then -- na porta: pelo meio do vão
		if o.waypoints then
			o.waypoints, o.nextPath = nil, 0 -- (o caminho que vinha não serve mais: do outro lado, pede outro na hora)
		end
		o.humanoid:MoveTo(goal)
		return
	end
	local waypoints, pathGoal = o.waypoints, o.pathGoal
	-- saindo de uma loja, o ponto do passeio mudou no meio do caminho: o que ele já tem também dá na rua, então termina (reto, bateria na parede)
	local same = waypoints ~= nil and pathGoal ~= nil and ((pathGoal - goal).Magnitude <= 6 or (leaving and not o.stuck and math.abs(pathGoal.Z) <= P.Cut.Street))
	if (o.stuck or leaving) and not same then
		if not o.pathBusy and now >= o.nextPath then
			o.nextPath = now + AI.PathCooldown
			computePathAsync(o, goal)
		end
		if leaving and o.pathBusy then
			stand(o) -- (é um instante: o Roblox está calculando)
			o.lastMoveAt = now
		else
			o.humanoid:MoveTo(goal)
		end
		return
	end
	if waypoints and same then
		o.wpIndex = Route.Next(waypoints, o.wpIndex, pos, clearLine)
		local wp = waypoints[o.wpIndex]
		if wp then
			if wp.Action == Enum.PathWaypointAction.Jump then
				o.humanoid.Jump = true
			end
			o.humanoid:MoveTo(wp.Position)
			return
		end
		o.waypoints = nil
		o.stuck = false
	end
	o.humanoid:MoveTo(goal)
end

---------------------------------------------------------------------
-- Lojas, alarme e quem segura
---------------------------------------------------------------------

local function scanShops()
	local list = {}
	for _, name in ShopBook.FOLDERS do -- as lojas, as lojinhas e os golpes grandes (o Museu do Sol)
		local place = Workspace:FindFirstChild(name)
		for _, shop in if place then place:GetChildren() else {} do
			local id = shop:GetAttribute("ShopId")
			local register = shop:FindFirstChild("Register")
			if shop:IsA("Model") and type(id) == "string" and register and register:IsA("BasePart") then
				local zone = PoliceRules.ZoneAt(register.Position.X, register.Position.Z)
				table.insert(list, { id = id, model = shop, zone = zone })
			end
		end
	end
	if #list > 0 then
		shopList = list
	end
end

-- onde o policial corre quando a loja toca o alarme: a porta da frente, na calçada
local function shopSpot(shop: Model): Vector3?
	local door = shop:FindFirstChild("FrontDoor")
	local center = door and door:FindFirstChild("Center")
	if center and center:IsA("BasePart") then
		return center.Position + center.CFrame.LookVector * 4
	end
	local register = shop:FindFirstChild("Register")
	if register and register:IsA("BasePart") then
		return register.Position
	end
	return nil
end

-- UserId -> id da loja que a pessoa está segurando (E no caixa ou no item), só das lojas em `alarmed`
local function holdersOf(alarmed: { [string]: Model }): { [number]: string }
	local out: { [number]: string } = {}
	for id, shop in alarmed do
		local register = shop:FindFirstChild("Register")
		local who = if register then register:GetAttribute("HeldBy") else nil
		if type(who) == "number" and who > 0 then
			out[who] = id
		end
		local items = shop:FindFirstChild("LootItems")
		for _, item in if items then items:GetChildren() else {} do
			local by = item:GetAttribute("HeldBy")
			if type(by) == "number" and by > 0 then
				out[by] = id
			end
		end
	end
	return out
end

---------------------------------------------------------------------
-- Um passo
---------------------------------------------------------------------

type Ctx = {
	now: number,
	people: { PoliceRules.Person },
	byId: { [number]: any },
	alarms: { [string]: boolean },
	shopModels: { [string]: Model },
	alarmZone: { [string]: number },
	fair: { [number]: boolean }, -- UserId -> dá para perseguir: de pé, à vista e fora de lugar seguro
}

local function carrying(player: any, character: Instance): boolean
	local c = character:GetAttribute("Carrying")
	if type(c) == "number" and c > 0 then
		return true
	end
	local carry = Registry.Carry
	return carry ~= nil and carry.IsCarrying(player) == true
end

local function patrol(o: Officer, now: number)
	if o.pauseUntil > now then
		return
	end
	local goal = o.goal
	if goal and now - o.goalSince > 40 then
		goal = nil -- não chegou nunca (preso): sorteia outro
	end
	if goal == nil then
		-- a pista inteira, de ponta a ponta, na mesma calçada (as pistas já são cortadas onde há obstáculo: nunca atravessa a rua)
		local lane = o.lane
		if lane == nil then
			lane = nearestLane(o.zone, o.root.Position)
			o.lane = lane
		end
		if lane == nil then
			return
		end
		local pos = o.root.Position
		goal = if flatDist(pos, lane.A) > flatDist(pos, lane.B) then lane.A else lane.B
		o.goal = goal
		o.goalSince = now
	end
	o.humanoid.WalkSpeed = patrolSpeed(o.zone)
	moveToward(o, goal, now)
	if flatDist(o.root.Position, goal) < 2.5 then
		o.goal = nil
		o.pauseUntil = now + rng:NextNumber(AI.PatrolPause[1], AI.PatrolPause[2])
		stand(o)
	end
end

-- volta para a pista mais perto depois de perseguir ou de correr ao alarme
local function backToLane(o: Officer, now: number)
	-- a pista de casa, no ponto mais perto (nunca a de outra calçada só porque a perseguição acabou lá; sem pista de casa, a mais perto)
	local lane = o.homeLane
	local point = if lane then closestOnLane(lane, o.root.Position) else nil
	if not lane then
		lane, point = nearestLane(o.zone, o.root.Position)
	end
	o.lane = lane
	o.goal = point
	o.goalSince = now
	o.pauseUntil = 0
	o.waypoints = nil
	o.stuck = false
end

-- sem nada a fazer e fora da rua: ele está saindo de uma loja. De um canto sem saída não sai nunca: aí vai direto para o posto (true)
local function strayed(o: Officer, now: number): boolean
	if math.abs(o.root.Position.Z) <= P.Cut.Street then
		o.astray = nil
		return false
	end
	local since = o.astray or now
	o.astray = since
	if now - since < P.Astray then
		return false
	end
	o.model:PivotTo(o.spawnCF)
	o.root.AssemblyLinearVelocity = Vector3.zero
	o.astray, o.goal, o.waypoints, o.stuck = nil, nil, nil, false
	o.lane = o.homeLane
	o.lastPos = o.root.Position
	return true
end

local function walkBack(o: Officer, now: number)
	local dist = flatDist(o.root.Position, o.post)
	if now < o.back :: number or dist < 3 then
		stand(o)
		return
	end
	o.humanoid.WalkSpeed = Crew.Pace(AI.Back, dist, o.downUntil - now)
	moveToward(o, o.post, now)
end

local function stepOfficer(o: Officer, now: number, ctx: Ctx)
	if o.knocked then
		if now >= o.downUntil then
			recoverOfficer(o)
		elseif o.back then
			walkBack(o, now)
		elseif now >= o.sitUntil then
			rise(o, now)
		end
		return
	end
	if o.slipUntil then
		if now < o.slipUntil then
			-- de cara no chão depois do bote: ele já levanta, então quem ele perseguia continua perseguido (se não chegou, caiu ou sumiu)
			local prey = if o.fell then ctx.byId[o.fell] else nil
			if prey and ctx.fair[o.fell :: number] then
				chasedNow[prey] = true
			end
			return
		end
		getUp(o, now)
	end
	if o.gloat then
		if now < o.gloat then
			return
		end
		o.gloat = nil
		o.model:SetAttribute("Gloat", nil)
	end
	if o.dive then
		chasedNow[o.dive.player] = true -- no meio do bote: o PoliceActs cuida dele até cair
		return
	end
	local alarm = o.alarmShop
	if alarm and not ctx.alarms[alarm] then
		o.alarmShop = nil
		alarm = nil
		backToLane(o, now)
	end
	local hasAttacker = o.attackerId ~= nil and now <= o.attackerUntil
	if not hasAttacker then
		o.attackerId = nil
	end
	if alarm or hasAttacker or o.targetId ~= nil then
		o.astray = nil
	end
	-- dormir (C-5): sem jogador por perto e sem nada a fazer, volta ao posto e para
	if not awakeZones[o.zone] and not alarm and not hasAttacker and o.targetId == nil and o.pantUntil == nil then
		if o.model:GetAttribute("Chasing") == true then
			o.model:SetAttribute("Chasing", false)
		end
		if strayed(o, now) then
			return
		elseif flatDist(o.root.Position, o.post) > 3 then
			o.rested = false
			o.humanoid.WalkSpeed = patrolSpeed(o.zone)
			moveToward(o, o.post, now)
		elseif not o.rested then
			o.rested = true
			stand(o)
			GuardBody.SetPose(o.anim, "Idle", 1)
		end
		return
	end
	o.rested = false

	-- alvo
	local d = o.data
	d.X, d.Z = o.root.Position.X, o.root.Position.Z
	-- com o alarme, quem veio da zona vizinha também persegue quem segura na zona da loja (o Pick só pega gente da Zone dele)
	d.Zone = if alarm then ctx.alarmZone[alarm] or o.zone else o.zone
	d.AttackerId = o.attackerId
	d.AttackerUntil = o.attackerUntil
	d.AlarmShop = alarm
	d.Target = o.targetId
	local maze = Registry.Maze
	local seen = if maze then maze.People(o, ctx.people) else ctx.people -- as cercas do labirinto escondem
	local people = seen
	if next(o.ignored) ~= nil then
		people = {}
		for _, person in seen do
			local untilAt = o.ignored[person.Id]
			if untilAt and now >= untilAt then
				o.ignored[person.Id] = nil
				untilAt = nil
			end
			if untilAt == nil then
				table.insert(people, person)
			end
		end
	end
	local picked = PoliceRules.Pick(d, people, now)
	local target = if picked then ctx.byId[picked] else nil
	local targetRoot = if target then rootOf(target) else nil
	local hunt = nil -- perdeu a pessoa de vista no labirinto: o que faz sem saber onde ela está (Maze.Hunt)
	if picked ~= nil and targetRoot then
		if picked ~= o.targetId then
			o.targetId = picked
			o.lastNear = now
			o.chaseSince = now
			PoliceActs.Say(o, "Start")
		end
		hunt = if maze then maze.Hunt(o, picked, targetRoot.Position, now) else nil
		if hunt == nil and (targetRoot.Position - o.root.Position).Magnitude <= P.Near then
			o.lastNear = now
		end
		if (hunt and hunt.Quit) or PoliceRules.GiveUp(o.lastNear, now) then
			o.ignored[picked] = now + P.GiveUpAfter -- desistiu: não escolhe de novo por um tempo
			if o.attackerId == picked then
				o.attackerId = nil
			end
			target, targetRoot = nil, nil
			PoliceActs.Quit(o, now)
		end
	end
	if not (target and targetRoot) then
		if o.targetId ~= nil then
			o.wasBusy = true
			if o.pantUntil == nil then
				PoliceActs.Stop(o)
			end
			dropTarget(o) -- (só na hora: sem alvo, o caminho é o da volta)
		end
		target, targetRoot = nil, nil
	end
	o.model:SetAttribute("Chasing", target ~= nil)

	if target and targetRoot then
		chasedNow[target] = true
		o.wasBusy = true
		o.goal = nil
		o.pantUntil = nil
		local hedges = maze ~= nil and maze.Inside(o.root.Position) -- entre as cercas do labirinto ele freia nas esquinas e o braço alcança menos
		o.pace = PoliceRules.Speed(o.zone, legsOf(target)) -- quem treinou muito leva um policial mais rápido
		o.humanoid.WalkSpeed = o.pace * (if hedges then Config.Maze.Run else 1)
		if hunt then
			PoliceActs.Lost(o, hunt.Ask == true)
			if hunt.Slow then
				o.humanoid.WalkSpeed = o.pace * Config.Maze.Pace
			end
			if hunt.Goal then
				moveToward(o, hunt.Goal, now)
			else
				stand(o)
			end
			return
		end
		local dist = (targetRoot.Position - o.root.Position).Magnitude
		if dist <= (if hedges then Config.Maze.Reach else P.Reach) and now >= o.nextAttack and not PoliceActs.Truce(target.UserId, now) and clearLine(o.root.Position, targetRoot.Position, target.Character) then
			-- só no passo do golpe ele para; na espera do próximo (Cooldown) segue o alvo, senão quem anda mais devagar abre
			-- uma distância a cada golpe e quase nunca é nocauteado
			stand(o)
			o.nextAttack = now + P.Cooldown
			local combat = Registry.Combat
			if combat and combat.DamagePlayer(target, PoliceRules.Damage(o.zone), nil, "police") then
				effect("Hit_Guard", targetRoot.Position, { by = o.model, on = target.Character })
				if o.model:GetAttribute("Body") and target.Character and target.Character:GetAttribute("Knocked") == true then
					PoliceActs.Stop(o)
					dropTarget(o)
					o.gloat = now + AI.Gloat
					o.model:SetAttribute("Gloat", true)
				end
			end
		elseif alarm and pushDoor(o, alarm, targetRoot.Position, now) then
			return
		else
			local goal = PoliceActs.Goal(o, target, targetRoot, now)
			if goal then
				moveToward(o, goal, now)
			end
		end
		return
	end

	-- alarme: corre até a loja
	if alarm then
		local shop = ctx.shopModels[alarm]
		local spot = if shop then shopSpot(shop) else nil
		o.wasBusy = true
		if spot then
			o.humanoid.WalkSpeed = PoliceRules.Speed(o.zone)
			o.goal = nil
			o.pantUntil = nil
			moveToward(o, PoliceActs.AlarmSpot(o, officers, alarm, spot), now)
			return
		end
	end

	if PoliceActs.Resting(o, now) then
		return -- desistiu agora: mãos no joelho, bufando
	end
	if strayed(o, now) then
		return
	end
	if o.wasBusy then
		o.wasBusy = false
		backToLane(o, now)
	end
	patrol(o, now)
end

-- policial perdido: sem corpo, caiu do mundo ou foi parar longe (arremessado). Zona 0 ou a duas zonas de distância nunca é
-- lugar de policial (o reforço do alarme vai no máximo à zona vizinha).
local function isLost(o: Officer): boolean
	if not o.model.Parent or not o.root.Parent or not o.humanoid.Parent then
		return true
	end
	local pos = o.root.Position
	if pos.Y ~= pos.Y or pos.Y < Config.Plots.FallY then
		return true
	end
	local zone = PoliceRules.ZoneAt(pos.X, pos.Z)
	return zone < o.zone - 1 or zone > o.zone + 1 or zone == 0
end

-- põe o policial perdido de volta no posto, de pé, com a vida cheia e sem nada na cabeça (alvo, alarme, caminho)
local function resetOfficer(o: Officer)
	warn("[Police] " .. o.id .. " perdido (" .. tostring(o.root.Position) .. "): volta ao posto")
	dropTarget(o)
	o.slipUntil = nil
	PoliceActs.Stop(o)
	o.attackerId = nil
	o.attackerUntil = 0
	o.alarmShop = nil
	o.goal = nil
	o.stuck = false
	o.pauseUntil = 0
	o.pushUntil = 0
	o.wasBusy = false
	o.lane = o.homeLane
	recoverOfficer(o, true)
end

local function animate(o: Officer)
	local v = o.root.AssemblyLinearVelocity
	local current = if o.anim then o.anim.pose else nil
	local pose, rate = GuardPose.Pick(Config.Animations.Guard, Vector3.new(v.X, 0, v.Z).Magnitude, o.knocked and not o.back, current)
	GuardBody.SetPose(o.anim, pose, rate)
end

-- avisa o Chase de quem algum policial persegue agora (nunca quem saiu do jogo)
local function report()
	local set: { [any]: boolean } = {}
	for player in chasedNow do
		if player.Parent ~= nil then
			set[player] = true
		end
	end
	Chase.Report("police", set)
	if Registry.Missions then
		Registry.Missions.Chased(set)
	end
end

local function aiStep()
	local now = os.clock()
	table.clear(chasedNow)

	-- as pessoas (uma vez por passo, para todos os policiais)
	local people: { PoliceRules.Person } = {}
	local byId: { [number]: any } = {}
	for _, player in allPlayers() do
		local character = player.Character
		local root = if player.Parent and character then rootOf(player) else nil
		if root and character then
			local vanished, radius = false, nil
			if Registry.Escape then
				vanished, radius = Registry.Escape.StateOf(player) -- a fuga: sumido, ou só de perto
			end
			table.insert(people, {
				Id = player.UserId,
				X = root.Position.X,
				Z = root.Position.Z,
				Carrying = carrying(player, character),
				Holding = nil,
				Tutorial = inTutorial(player),
				Knocked = character:GetAttribute("Knocked") == true,
				Vanished = vanished,
				PickRadius = radius,
			})
			byId[player.UserId] = player
		end
	end

	-- zonas acordadas: com jogador na zona ou nas vizinhas (confere a cada WakeCheck)
	if now >= nextWake then
		nextWake = now + P.WakeCheck
		table.clear(awakeZones)
		for _, person in people do
			local z = PoliceRules.ZoneAt(person.X, person.Z)
			for k = z - 1, z + 1 do
				awakeZones[k] = true
			end
		end
	end

	-- alarmes das lojas de zonas com polícia (só as acordadas ou as que já têm reforço a caminho)
	if shopList == nil then
		scanShops()
	end
	local alarms: { [string]: boolean } = {}
	local alarmZone: { [string]: number } = {}
	local shopModels: { [string]: Model } = {}
	local shops = Registry.Shops
	if shopList and shops then
		for _, shop in shopList do
			if (P.PerZone[shop.zone] or 0) >= 1 and (awakeZones[shop.zone] or alarmTracked[shop.id]) then
				local ok, on = pcall(shops.AlarmOn, shop.id)
				if ok and on == true then
					alarms[shop.id] = true
					alarmZone[shop.id] = shop.zone
					shopModels[shop.id] = shop.model
				end
			end
		end
	end
	for id in alarmTracked do
		if not alarms[id] then
			alarmTracked[id] = nil
		end
	end
	for id in alarms do
		if not alarmTracked[id] then
			alarmTracked[id] = true
			local zone = alarmZone[id]
			local list = {}
			for _, o in officers do
				table.insert(list, { Id = o.id, Zone = o.zone, Busy = o.knocked or o.targetId ~= nil or o.alarmShop ~= nil })
			end
			local chosen: { [string]: boolean } = {}
			for _, oid in PoliceRules.Reinforce(zone, list) do
				chosen[oid] = true
			end
			for _, o in officers do
				if chosen[o.id] and not o.knocked then
					o.alarmShop = id
					o.goal = nil
					o.rested = false
				end
			end
		end
	end
	if next(alarms) ~= nil then
		local held = holdersOf(shopModels)
		for _, person in people do
			person.Holding = held[person.Id]
		end
	end

	local fair: { [number]: boolean } = {}
	for _, person in people do
		fair[person.Id] = not (person.Knocked or person.Vanished or person.Tutorial or PoliceRules.Safe(person.X, person.Z))
	end
	PoliceActs.Measure(people, now)
	PoliceActs.Roles(officers, now)

	local ctx: Ctx = { now = now, people = people, byId = byId, alarms = alarms, shopModels = shopModels, alarmZone = alarmZone, fair = fair }
	for model, o in officers do
		local okLost, lost = pcall(isLost, o)
		if okLost and not lost then
			local last = o.trail[#o.trail]
			if last and flatDist(last, o.root.Position) > MOVED then -- puseram ele noutro lugar: nem o caminho que tinha nem por onde veio servem dali
				table.clear(o.trail)
				o.waypoints, o.stuck, o.snags, o.nextPath = nil, false, 0, 0
			end
			if math.abs(o.root.Position.Z) > P.Cut.Street then
				Route.Mark(o.trail, o.root.Position)
			else
				table.clear(o.trail)
				o.trail[1] = o.root.Position -- (de onde ele sai da rua, se sair)
				o.snags = 0
			end
			local ok, err = pcall(stepOfficer, o, now, ctx)
			if not ok then
				warn("[Police] erro na IA de " .. o.id .. ":", err)
			end
			if o.anim and o.model.Parent and not o.rested and not o.slipUntil then
				local okAnim, errAnim = pcall(animate, o)
				if not okAnim then
					warn("[Police] erro na animação de " .. o.id .. ":", errAnim)
				end
			end
		elseif o.model.Parent and o.root.Parent and o.humanoid.Parent then
			local okReset, errReset = pcall(resetOfficer, o) -- caiu do mundo ou foi arremessado: volta ao posto
			if not okReset then
				warn("[Police] erro ao devolver " .. o.id .. " ao posto:", errReset)
			end
		else
			-- o corpo sumiu: refaz no posto (numa thread própria, o corpo R15 é pedido ao Roblox)
			officers[model] = nil
			pcall(function()
				model:Destroy()
			end)
			local zone, n = o.zone, o.n
			warn("[Police] " .. o.id .. " sumiu: refazendo no posto")
			task.spawn(function()
				local okSpawn, errSpawn = pcall(spawnOfficer, zone, n)
				if not okSpawn then
					warn("[Police] refazer " .. zone .. "_" .. n .. " falhou:", errSpawn)
				end
			end)
		end
	end
	local okCar, errCar = pcall(PoliceCar.Step, chasedNow, PoliceActs.Track, now)
	if not okCar then
		warn("[Police] erro na viatura:", errCar)
	end
end

---------------------------------------------------------------------
-- Início
---------------------------------------------------------------------

-- os policiais de agora, para a fuga: { Model, Root, Down, Harmless, System }
function Police.Bodies(): { any }
	local list = {}
	for model, o in officers do
		if model.Parent and o.root.Parent then
			table.insert(list, { Model = model, Root = o.root, Down = o.knocked or o.slipUntil ~= nil, Harmless = false, System = Police })
		end
	end
	return list
end

-- larga o jogador agora (a fuga, ou ele saiu do jogo): esquece-o como alvo e agressor e avisa o Chase na hora
function Police.Forget(player: Player)
	local id = player.UserId
	for _, o in officers do
		if o.targetId == id then
			dropTarget(o)
			o.wasBusy = true
		end
		if o.fell == id or (o.dive and o.dive.id == id) then
			o.fell = nil
			o.dive = nil
		end
		if o.attackerId == id then
			o.attackerId = nil
		end
		o.ignored[id] = nil
	end
	PoliceActs.Forget(id)
	chasedNow[player] = nil
	report()
end

function Police.OnPlayerRemoving(player: Player)
	Police.Forget(player)
end

function Police.Init()
	PoliceActs.Init({ Clear = clearLine, Stand = stand, Slip = layDown, ToServer = giveToServer })
	folder = Workspace:FindFirstChild("Police") :: Folder
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = "Police"
		folder.Parent = Workspace
	end
	for _, old in folder:GetChildren() do
		if old:IsA("Model") and old:GetAttribute("IsPolice") == true then
			old:Destroy() -- servidor reaproveitado: nunca dois conjuntos de policiais
		end
	end
	PoliceCar.Init(folder)

	task.spawn(function()
		while true do
			task.wait(AI.Tick)
			local ok, err = pcall(aiStep)
			if not ok then
				warn("[Police] erro no laço:", err)
			end
			-- sempre, mesmo se o passo deu erro antes dos policiais: o Chase nunca fica com o conjunto velho
			local okReport, errReport = pcall(report)
			if not okReport then
				warn("[Police] erro ao avisar o Chase:", errReport)
			end
		end
	end)

	-- os bonecos do Blender não andaram neste servidor: o passo da IA vê que o corpo sumiu e refaz cada um no posto, no corpo de antes
	GuardBody.OnFail(function()
		for model in officers do
			if model:GetAttribute("Body") then
				model:Destroy()
			end
		end
	end)

	task.spawn(function()
		local ok, err = pcall(readLanes)
		if not ok then
			warn("[Police] pistas falharam:", err)
		end
		local total = 0
		for zone = 2, Config.Map.ActiveZones do
			for n = 1, P.PerZone[zone] or 0 do
				if total >= P.Max then
					return
				end
				total += 1
				-- o corpo R15 é pedido ao Roblox (pode ceder): cada um na sua thread
				task.spawn(function()
					local okSpawn, errSpawn = pcall(spawnOfficer, zone, n)
					if not okSpawn then
						warn("[Police] policial " .. zone .. "_" .. n .. " falhou:", errSpawn)
					end
				end)
			end
		end
	end)
end

return Police
