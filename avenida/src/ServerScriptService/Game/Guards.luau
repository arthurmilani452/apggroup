--[[
	Guards: seguranças, câmeras e lasers dos estabelecimentos (GDD 7.3).
	- Um segurança por GuardPost (Workspace.Guards.<Loja>_<Post>), com IsGuard, Kind, Health, Knocked, Chasing.
	- Um laço só (a cada Config.GuardAI.Tick) cuida de todos: patrulha em volta do posto; com alarme ou depois
	  de apanhar, persegue sem passar de LeashRadius do posto. Caminho (PathfindingService) só quando o
	  caminho direto está bloqueado, em outra thread e com intervalo mínimo.
	- Vida zero: nocaute por DownTime. Fica sentado e tonto, levanta e volta ao posto a pé (atributo Back), ainda fora da briga; no fim do tempo, volta cheio.
	- Câmeras (Eletronicos): com alarme, jogador no cone por SeeTime traz um reforço (Extra) pela BackDoor: ele empurra a porta e tropeça (atributo Arrive) e, na
	  hora de ir embora (caiu, ou o alarme acabou), sai por ela.
	- Só os bonecos feitos no Blender (atributo Body): quem derrubou alguém comemora (atributo Gloat) e quem correu e perdeu a pessoa bufa um instante, com as
	  mãos no joelho (atributo Tired), antes de voltar.
	- Passeando ele anda (PatrolSpeed), voltando para o posto trota (ReturnSpeed) e correr é só atrás de alguém (a Speed do tipo).
	- Lasers (Joalheria): ligam/desligam a cada Period; pisar num ligado tira fôlego e liga o alarme (menos quem está abrindo a vitrine do Lendário).
	- Corpo: o GuardBody monta o boneco feito no Blender, que cada tela anima (GuardLife); sem ele, um R15 do Roblox com uniforme, e aí o mesmo laço da IA
	  escolhe a animação (Idle/Walk/Run, pelo GuardPose) pela velocidade no chão. Tonto não toca nada (as estrelas mostram).
	- Porta da frente (Task 19): perseguindo, ou voltando para o posto, com a porta fechada da loja entre ele (ao alcance
	  dela) e aonde vai, empurra (ShopDoors.PushFor abre) e fica parado pelo tempo devolvido. Sem o ShopDoors no
	  Registry, nada muda.
	- Contratado (Guards.Hire, os da casa de cada um: Game/HomeGuards): só vai atrás de quem a lista dele diz. Com Sight ele só nota quem chega a essa
	  distância e leva Wake segundos de susto (atributo Awake); com Still não passeia, espera no posto olhando a porta; By diz ao Combat quem bateu;
	  derrubou alguém, fica Gloat segundos por cima, olhando (atributo Gloat), antes de voltar.
	Violência Leve: o Humanoid do segurança nunca morre.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Crew = require(ReplicatedStorage.Shared.Crew)
local GuardPose = require(ReplicatedStorage.Shared.GuardPose)
local GuardBody = require(script.Parent.GuardBody)
local Chase = require(script.Parent.Chase)
local Registry = require(script.Parent.Registry)
local Route = require(script.Parent.Route)

local Guards = {}

type Exit = { At: CFrame, Open: (out: boolean) -> () } -- o chão em frente à porta, olhando para a sala; e o aviso à tela de cada um para abri-la

type Guard = {
	model: Model,
	root: BasePart,
	humanoid: Humanoid,
	kind: string,
	shopId: string,
	extra: boolean,
	post: Vector3, -- centro do posto (chão não importa: só X e Z contam para a guia)
	spawnCF: CFrame,
	knocked: boolean,
	downUntil: number,
	sitUntil: number, -- (nocauteado) sentado e tonto até aqui
	back: number?, -- (nocauteado) levantou: volta a pé a partir daqui
	exit: Exit?, -- a porta por onde ele chegou e por onde vai embora (o reforço da câmera; o contratado que chegou com gente na casa)
	leaving: boolean?, -- indo embora: vai até essa porta e some por ela
	gone: number?, -- já está passando por ela: quando some
	arrive: number?, -- o reforço chegando: empurrando a porta até aqui
	crafted: boolean, -- o boneco feito no Blender: tem jeito de comemorar e de cansar
	ranSince: number?, -- desde quando corre atrás de alguém
	tired: number?, -- perdeu a pessoa: bufando até aqui
	slipUntil: number?, -- escorregou na casca de banana: caído até aqui
	attacker: Player?,
	attackerUntil: number,
	nextAttack: number,
	nextPatrol: number,
	patrolGoal: Vector3?,
	wasAlarm: boolean,
	waypoints: { PathWaypoint }?,
	wpIndex: number,
	pathGoal: Vector3?,
	pathBusy: boolean,
	nextPath: number,
	detour: number, -- travou: até aqui vai pelo caminho, mesmo com a linha reta livre
	astray: number?, -- sem ninguém para perseguir e longe do posto desde aqui
	lastPos: Vector3,
	lastMoveAt: number,
	lastStepAt: number, -- última vez que o moveToward rodou (parado antes disso = começou a andar agora)
	pushUntil: number, -- empurrando a porta da frente da loja (Task 19): parado até aqui
	awake: number?, -- (Sight) quando notou alguém; nil = ainda não notou ninguém
	sawAt: number, -- (Sight) a última vez que teve um alvo
	gloat: number?, -- (Gloat) por cima de quem derrubou até aqui
	anim: GuardBody.Anim?, -- Idle/Walk/Run no Animator (nil no corpo de blocos)
}

type Shop = {
	id: string,
	model: Model,
	register: BasePart?,
	backDoor: BasePart?,
	prey: (() -> { Player })?, -- de quem os seguranças daqui vão atrás (o Banco Cofrão); nil = a regra das lojas (alarme, quem bateu)
	marks: { [string]: any }?, -- (Guards.Hire) os atributos que o contratado leva: de que casa ele é
	extras: number, -- contador só para dar nome
	pendingExtras: number, -- reforços sendo montados (o corpo R15 pode demorar um pouco)
	cameras: { Camera },
	lasers: { BasePart },
}

type Camera = { part: BasePart, seen: { [Player]: number }, spotting: boolean }

local rng = Random.new()
local guards: { [Model]: Guard } = {}
local chasedNow: { [Player]: boolean } = {} -- quem algum segurança tem como alvo neste passo (o aiStep refaz a cada passo)
local shops: { [string]: Shop } = {}
local folder: Folder
local laserHit: { [Player]: boolean } = {}
local guardCount = 0 -- número de cada segurança na ordem em que nasce (escolhe o tom de pele)

---------------------------------------------------------------------
-- Utilidades
---------------------------------------------------------------------

local function effect(name: string, at: Vector3 | Instance, extra: { [string]: any }?)
	if Registry.Remotes then
		Registry.Remotes.Effect:FireAllClients(name, at, extra)
	end
end

local function rootOf(player: Player): BasePart?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

local function playerKnocked(player: Player): boolean
	return player.Character == nil or player.Character:GetAttribute("Knocked") == true
end

local function flat(v: Vector3): Vector3
	return Vector3.new(v.X, 0, v.Z)
end

local function flatDist(a: Vector3, b: Vector3): number
	return (flat(a) - flat(b)).Magnitude
end

-- raycast que ignora os seguranças, os personagens e peças sem colisão; true = caminho livre até `to`
local function clearLine(from: Vector3, to: Vector3, extraIgnore: { Instance }?, allow: Model?): boolean
	local maze = Registry.Maze
	if maze and not maze.Clear(from, to) then
		return false -- tem uma cerca viva do labirinto no meio, mesmo a que a pessoa atravessa
	end
	local ignore: { Instance } = { folder }
	for _, p in Players:GetPlayers() do
		if p.Character and p.Character ~= allow then
			table.insert(ignore, p.Character)
		end
	end
	if extraIgnore then
		for _, i in extraIgnore do
			table.insert(ignore, i)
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
-- Corpo (o GuardBody monta; aqui só nasce, cai e volta)
---------------------------------------------------------------------

local function giveToServer(root: BasePart)
	pcall(function()
		root:SetNetworkOwner(nil) -- só vale com a peça solta (não ancorada)
	end)
end

-- ponto no chão (`floorY`), virado para `lookAt`; o spawnGuard sobe até HipHeight + raiz/2
local function spawnCFrame(x: number, floorY: number, z: number, lookAt: Vector3?): CFrame
	local pos = Vector3.new(x, floorY, z)
	if lookAt then
		return CFrame.lookAt(pos, Vector3.new(lookAt.X, pos.Y, lookAt.Z))
	end
	return CFrame.new(pos)
end

local AI = Config.GuardAI

-- de frente para alguém. Bem em cima da pessoa não há para onde virar (o CFrame sairia sem número e o Roblox jogaria a peça para fora do mapa): fica como está
local function turnTo(root: BasePart, to: Vector3)
	local way = flat(to - root.Position)
	if way.Magnitude > 0.05 then
		root.CFrame = CFrame.lookAt(root.Position, root.Position + way)
	end
end

-- a que velocidade anda agora (o Humanoid só recebe quando muda)
local function pace(guard: Guard, speed: number)
	if guard.humanoid.WalkSpeed ~= speed then
		guard.humanoid.WalkSpeed = speed
	end
end

-- cf = o chão do posto. Com exit ele nasce em frente à porta, passando por ela, e daí em diante o posto o chama
local function spawnGuard(shopId: string, name: string, kind: string, cf: CFrame, extra: boolean, exit: Exit?): Guard?
	local def = Config.Guards[kind]
	if not def then
		return nil
	end
	guardCount += 1
	local model = GuardBody.Build(name, kind, guardCount, if extra then "Extra" else nil)
	local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	local root = model.PrimaryPart :: BasePart
	humanoid.MaxHealth = math.huge -- Violência Leve: o Humanoid nunca morre; a vida é o atributo Health
	humanoid.Health = math.huge
	humanoid.BreakJointsOnDeath = false
	humanoid.RequiresNeck = false
	humanoid.WalkSpeed = def.Patrol or AI.PatrolSpeed
	humanoid.NameDisplayDistance = 0
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	model:SetAttribute("IsGuard", true)
	model:SetAttribute("Kind", kind)
	model:SetAttribute("ShopId", shopId)
	model:SetAttribute("Post", name:match("_(.+)$") or name)
	model:SetAttribute("Health", def.Health)
	model:SetAttribute("MaxHealth", def.Health)
	model:SetAttribute("Knocked", false)
	model:SetAttribute("Chasing", false)
	model:SetAttribute("Extra", extra)
	for _, state in { Enum.HumanoidStateType.Seated, Enum.HumanoidStateType.FallingDown, Enum.HumanoidStateType.Ragdoll, Enum.HumanoidStateType.Climbing } do
		humanoid:SetStateEnabled(state, false) -- nada de segurança caído de lado ou voando
	end
	-- raiz exatamente em chão + HipHeight + raiz.Size.Y/2 (a HipHeight é a do boneco: o pé fica no chão)
	cf = GuardBody.Place(model, cf)
	if exit then
		GuardBody.Place(model, exit.At)
		model:SetAttribute("Arrive", true) -- antes de aparecer: a tela já o recebe do lado de dentro da porta
	end
	model.Parent = folder
	giveToServer(root)
	local okAnim, anim = pcall(GuardBody.LoadAnim, model) -- precisa estar no Workspace
	if not okAnim then
		warn("[Guards] animações de " .. name .. " falharam:", anim)
	end
	local now = os.clock()
	local guard: Guard = {
		model = model,
		root = root,
		humanoid = humanoid,
		kind = kind,
		shopId = shopId,
		extra = extra,
		post = cf.Position,
		spawnCF = cf,
		knocked = false,
		downUntil = 0,
		sitUntil = 0,
		back = nil,
		exit = exit,
		leaving = nil,
		gone = nil,
		arrive = nil,
		crafted = model:GetAttribute("Body") ~= nil,
		ranSince = nil,
		tired = nil,
		attacker = nil,
		attackerUntil = 0,
		nextAttack = 0,
		nextPatrol = now + rng:NextNumber(0, Config.GuardAI.PatrolPause[2]),
		patrolGoal = nil,
		wasAlarm = false,
		waypoints = nil,
		wpIndex = 1,
		pathGoal = nil,
		pathBusy = false,
		nextPath = 0,
		detour = 0,
		astray = nil,
		lastPos = root.Position,
		lastMoveAt = now,
		lastStepAt = 0,
		pushUntil = 0,
		awake = nil,
		sawAt = 0,
		anim = if okAnim then anim else nil,
	}
	guards[model] = guard
	if exit then
		guard.arrive = now + AI.Extra.Arrive
		exit.Open(false)
	end
	return guard
end

local function removeGuard(guard: Guard)
	guards[guard.model] = nil
	guard.model:Destroy()
end

-- o corpo pode demorar para ficar pronto. Se nesse meio tempo a loja mudou de dono (a casa trocou ou dispensou o segurança), ele nem fica
local function station(shopId: string, name: string, kind: string, cf: CFrame, extra: boolean, exit: Exit?): Guard?
	local shop = shops[shopId]
	local guard = spawnGuard(shopId, name, kind, cf, extra, exit)
	if guard and shops[shopId] ~= shop then
		removeGuard(guard)
		return nil
	end
	if guard and shop and shop.marks then
		for mark, value in shop.marks do
			guard.model:SetAttribute(mark, value)
		end
	end
	return guard
end

-- os bonecos do Blender não andaram neste servidor (GuardBody.OnFail): cada um volta ao posto no corpo de antes (quem já ia embora só vai)
local function rebuild()
	for _, guard in table.clone(guards) do
		if guard.crafted then
			local floor = guard.spawnCF * CFrame.new(0, -guard.humanoid.HipHeight - guard.root.Size.Y / 2, 0)
			local name = guard.model.Name
			removeGuard(guard)
			if not guard.leaving then
				task.spawn(function() -- (o corpo R15 é pedido ao Roblox: pode demorar)
					local new = station(guard.shopId, name, guard.kind, floor, guard.extra)
					if new then
						new.exit = guard.exit
					end
				end)
			end
		end
	end
end

---------------------------------------------------------------------
-- Nocaute e volta
---------------------------------------------------------------------

-- larga o que estava fazendo: chegando, comemorando, bufando, caído na casca de banana
local function settle(guard: Guard)
	guard.arrive, guard.gloat, guard.tired, guard.ranSince, guard.slipUntil, guard.astray = nil, nil, nil, nil, nil, nil
	for _, mark in { "Arrive", "Gloat", "Tired" } do
		guard.model:SetAttribute(mark, nil)
	end
end

local function knockGuard(guard: Guard)
	if guard.knocked then
		return
	end
	local now = os.clock()
	settle(guard)
	guard.knocked = true
	guard.attacker = nil
	guard.waypoints = nil
	local total = if guard.extra then AI.ExtraDownDelay else Config.Guards[guard.kind].Down or AI.DownTime
	guard.sitUntil = now + (if guard.extra then total else Crew.Down(AI.Back, total))
	guard.downUntil = now + total
	guard.leaving = guard.extra
	guard.model:SetAttribute("Knocked", true)
	guard.model:SetAttribute("Chasing", false)
	GuardBody.SetPose(guard.anim, nil, 1) -- tonto não anda nem respira: as estrelas mostram
	guard.humanoid:MoveTo(guard.root.Position)
	guard.root.AssemblyLinearVelocity = Vector3.zero
	guard.root.Anchored = true
	effect("Dizzy", guard.model, { seconds = guard.downUntil - now }) -- as estrelas duram o tempo caído
end

-- escorregou na casca de banana: ancorado por `seconds`, sem andar nem bater; depois volta ao que fazia
function Guards.Slip(model: Model, seconds: number): boolean
	local guard = guards[model]
	if not guard or guard.knocked or guard.slipUntil then
		return false
	end
	settle(guard)
	guard.slipUntil = os.clock() + seconds
	GuardBody.SetPose(guard.anim, nil, 1)
	guard.humanoid:MoveTo(guard.root.Position)
	guard.root.AssemblyLinearVelocity = Vector3.zero
	guard.root.Anchored = true
	return true
end

-- levanta de onde caiu: solta a raiz e, depois do tempo de se pôr de pé, sai andando (stepBack). Continua fora da briga: Knocked fica ligado
local function rise(guard: Guard, now: number)
	guard.back = now + AI.Back.Up
	guard.root.AssemblyLinearVelocity = Vector3.zero
	guard.root.Anchored = false
	giveToServer(guard.root)
	guard.waypoints = nil
	guard.lastPos = guard.root.Position
	guard.lastMoveAt = now
	guard.model:SetAttribute("Back", true)
end

local function recoverGuard(guard: Guard)
	local maxHealth = guard.model:GetAttribute("MaxHealth")
	guard.model:SetAttribute("Health", if type(maxHealth) == "number" then maxHealth else Config.Guards[guard.kind].Health)
	local pos = guard.root.Position
	if not guard.back or pos.Y < Config.Plots.FallY or flatDist(pos, guard.post) > AI.Back.Far then
		guard.model:PivotTo(guard.spawnCF) -- não chegou a levantar, ou foi parar onde não devia: direto para o posto
	end
	guard.root.AssemblyLinearVelocity = Vector3.zero
	guard.root.Anchored = false
	giveToServer(guard.root)
	guard.knocked = false
	guard.back = nil
	guard.lastPos = guard.root.Position
	guard.lastMoveAt = os.clock()
	guard.model:SetAttribute("Back", nil)
	guard.model:SetAttribute("Knocked", false)
end

-- Combat avisa: o segurança apanhou (a vida já foi baixada)
function Guards.OnHit(model: Model, attacker: Player?)
	local guard = guards[model]
	if not guard or guard.knocked then
		return
	end
	if attacker and attacker.Parent and Config.Guards[guard.kind].Damage > 0 then
		guard.attacker = attacker
		guard.attackerUntil = os.clock() + Config.GuardAI.AttackerMemory
	end
	local health = model:GetAttribute("Health")
	if type(health) == "number" and health <= 0 then
		knockGuard(guard)
	end
end

---------------------------------------------------------------------
-- Movimento
---------------------------------------------------------------------

local function computePathAsync(guard: Guard, goal: Vector3)
	guard.pathBusy = true
	task.spawn(function()
		local home = goal == guard.post or guard.leaving == true -- (um ponto do passeio pode cair dentro de um móvel: não vale procurar tanto)
		local ok, waypoints = pcall(Route.Find, guard.root.Position, goal, guard.model:GetAttribute("Chasing") == true, if home then clearLine else nil)
		guard.pathBusy = false
		if ok and guard.model.Parent and (guard.back or not guard.knocked) then -- (nocauteado que já levantou volta a pé)
			guard.waypoints = waypoints
			guard.wpIndex = 2
			guard.pathGoal = goal
		end
	end)
end

local function moveToward(guard: Guard, goal: Vector3, now: number)
	local root, humanoid = guard.root, guard.humanoid
	local pos = root.Position
	if flatDist(pos, goal) < 2 then
		return
	end
	if Registry.Maze then
		goal = Registry.Maze.Way(pos, goal) -- no labirinto, pelos corredores
	end
	local chasing = guard.model:GetAttribute("Chasing") == true
	if Registry.ShopDoors then
		goal = Registry.ShopDoors.Way(pos, goal, chasing) -- na porta da frente, pelo meio do vão
	end
	-- estava parado (pausa do passeio, batendo, voltando de tonto): o relógio de "travado" começa agora, senão o
	-- primeiro passo depois da pausa parece travado e ele pula à toa
	if now - guard.lastStepAt > Config.GuardAI.Tick * 3 then
		guard.lastPos = pos
		guard.lastMoveAt = now
		guard.lastStepAt = now
	end
	GuardBody.Walked(guard.model, guard.root, now - guard.lastStepAt)
	guard.lastStepAt = now
	-- travado (não saiu do lugar): pula e libera um cálculo de caminho
	if now - guard.lastMoveAt >= Config.GuardAI.StuckTime then
		if (pos - guard.lastPos).Magnitude < 1 then
			humanoid.Jump = true
			guard.nextPath = 0
			guard.waypoints = nil
			guard.detour = now + AI.Detour
		end
		guard.lastPos = pos
		guard.lastMoveAt = now
	end
	-- (a linha é fina: pode passar rente à quina em que o corpo encosta. Quem só anda pela loja confere se o corpo cabe; quem travou vai um tempo pelo caminho)
	local blocked = now < guard.detour
		or not clearLine(pos + Vector3.new(0, -1, 0), Vector3.new(goal.X, pos.Y - 1, goal.Z), nil, nil)
		or not (chasing or Route.Fits(clearLine, pos, goal))
	if not blocked then
		guard.waypoints = nil
		humanoid:MoveTo(goal)
		return
	end
	local waypoints = guard.waypoints
	local pathGoal = guard.pathGoal
	if not waypoints or not pathGoal or (pathGoal - goal).Magnitude > 6 then
		if not guard.pathBusy and now >= guard.nextPath then
			guard.nextPath = now + Config.GuardAI.PathCooldown
			computePathAsync(guard, goal)
		end
		humanoid:MoveTo(goal) -- enquanto o caminho não chega, tenta direto
		return
	end
	guard.wpIndex = Route.Next(waypoints, guard.wpIndex, pos, clearLine)
	local wp = waypoints[guard.wpIndex]
	if not wp then
		guard.waypoints = nil
		guard.detour = 0
		humanoid:MoveTo(goal)
		return
	end
	if wp.Action == Enum.PathWaypointAction.Jump then
		humanoid.Jump = true
	end
	humanoid:MoveTo(wp.Position)
end

-- Task 19: a porta da frente da loja fechada entre ele (ao alcance dela) e `goal` (o alvo, ou o posto na volta): empurra
-- (ShopDoors.PushFor abre a porta para longe dele) e fica parado pelo tempo devolvido. true = parado agora (empurrando ou
-- esperando a porta). Sem o ShopDoors no Registry (ou sem porta), false e nada muda.
local function pushDoor(guard: Guard, goal: Vector3, now: number): boolean
	if now < guard.pushUntil then
		guard.humanoid:MoveTo(guard.root.Position)
		return true
	end
	local doors = Registry.ShopDoors
	if doors == nil or not doors.Blocks(guard.shopId, guard.root.Position, goal) then
		return false
	end
	local waitFor = doors.PushFor(guard.shopId, guard.root.Position)
	if waitFor <= 0 then
		return false
	end
	guard.pushUntil = now + waitFor
	guard.waypoints = nil
	guard.humanoid:MoveTo(guard.root.Position)
	return true
end

---------------------------------------------------------------------
-- Alvo
---------------------------------------------------------------------

-- a fuga: (sumido, até onde o segurança o escolhe; nil = o alcance de sempre)
local function escapeState(player: Player): (boolean, number?)
	if Registry.Escape then
		return Registry.Escape.StateOf(player)
	end
	return false, nil
end

local function validTarget(guard: Guard, player: Player): BasePart?
	if not player.Parent or playerKnocked(player) or (escapeState(player)) then
		return nil
	end
	local root = rootOf(player)
	if root and flatDist(root.Position, guard.post) <= Config.GuardAI.LeashRadius then
		return root
	end
	return nil
end

local function pickTarget(guard: Guard, now: number, alarm: boolean): (Player?, BasePart?)
	local shop = shops[guard.shopId]
	local prey = if shop and shop.prey then shop.prey() else nil
	if prey then
		guard.attacker = nil -- quem manda é a lista: quem só bateu nele não conta
	end
	local attacker = guard.attacker
	if attacker then
		local root = if now < guard.attackerUntil then validTarget(guard, attacker) else nil
		if root then
			return attacker, root
		end
		guard.attacker = nil
	end
	if not alarm and not prey then
		return nil, nil
	end
	local sight = Config.Guards[guard.kind].Sight
	-- o reforço foi chamado por causa de alguém: vai atrás em qualquer canto da loja (a porta dele fica no fundo, a uns 50 studs do caixa)
	local reach = if guard.extra then AI.LeashRadius elseif sight and not guard.awake then sight else AI.ChaseRadius
	local best, bestRoot, bestDist = nil, nil, reach
	for _, player in prey or Players:GetPlayers() do
		local root = validTarget(guard, player)
		if root then
			local dist = (root.Position - guard.root.Position).Magnitude
			local _, radius = escapeState(player)
			if dist <= bestDist and dist <= (radius or math.huge) then
				best, bestRoot, bestDist = player, root, dist
			end
		end
	end
	return best, bestRoot
end

local function shout(guard: Guard)
	local head = guard.model:FindFirstChild("Head")
	effect("Shout", if head then head else guard.root)
	if not Registry.Remotes then
		return
	end
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if root and (root.Position - guard.root.Position).Magnitude <= Config.GuardAI.ChaseRadius then
			Registry.Remotes.NotifyPlayer(player, "PEGA_LADRAO", nil, "bad")
		end
	end
end

-- a porta dos fundos da loja do reforço: o ponto do lado de dentro, a `step` studs dela, e para onde ela olha
local function backDoorSpot(shop: Shop?, step: number): (Vector3?, Vector3?)
	local door = shop and shop.backDoor
	if not (shop and door) then
		return nil, nil
	end
	local inward = if shop.register then flat(shop.register.Position - door.Position) else Vector3.zero
	-- reto para dentro da loja (as lojas são alinhadas com o mapa): bem em frente à porta
	local dir = if math.abs(inward.X) > math.abs(inward.Z) then Vector3.new(math.sign(inward.X), 0, 0) else Vector3.new(0, 0, if inward.Z < 0 then -1 else 1)
	return Vector3.new(door.Position.X, door.Position.Y - door.Size.Y / 2, door.Position.Z) + dir * step, dir
end

-- acabou o serviço dele: fora da briga, vai embora por onde veio
local function leave(guard: Guard, now: number)
	settle(guard)
	guard.knocked, guard.leaving = true, true
	guard.downUntil = now
	guard.model:SetAttribute("Knocked", true)
	guard.model:SetAttribute("Chasing", false)
	rise(guard, now - AI.Back.Up)
end

-- de pé, tonto e fora da briga: volta a pé para o posto; quem vai embora, para a porta por onde chegou, e some por ela
local function stepBack(guard: Guard, now: number)
	local wakes = guard.back :: number
	if now < wakes then
		guard.humanoid:MoveTo(guard.root.Position)
		return
	end
	local goal = guard.post
	if guard.leaving then
		local exit, gone, at = guard.exit, guard.gone, guard.root.Position
		if gone then
			if now >= gone then
				removeGuard(guard)
			end
			return
		end
		goal = if exit then exit.At.Position else at
		if flatDist(at, goal) <= AI.Extra.Near or now >= wakes + AI.Extra.Leave then
			guard.gone = now
			local to = if exit then Vector3.new(goal.X, at.Y, goal.Z) - exit.At.LookVector * AI.Extra.Deep else at
			local dist = (to - at).Magnitude
			if exit and dist > 0.1 and dist < AI.Extra.Reach then -- parado, de frente para a porta: a tela o faz andar para dentro dela
				guard.gone = now + dist / AI.Back.Speed
				guard.root.Anchored = true
				guard.root.CFrame = CFrame.lookAt(at, to)
				guard.model:SetAttribute("Leave", dist)
				exit.Open(true)
			end
			return
		end
	end
	local dist = flatDist(guard.root.Position, goal)
	pace(guard, Crew.Pace(AI.Back, dist, if guard.leaving then 0 else guard.downUntil - now))
	if dist < 2 then
		guard.humanoid:MoveTo(guard.root.Position)
	elseif not pushDoor(guard, goal, now) then
		moveToward(guard, goal, now)
	end
end

-- sem ninguém para perseguir. Correu e perdeu a pessoa: bufa um instante antes de voltar (true = parado, bufando)
local function puff(guard: Guard, now: number): boolean
	local since = guard.ranSince
	guard.ranSince = nil
	if since and guard.crafted and now - since >= AI.Tired.After then
		guard.tired = now + AI.Tired.For
		guard.model:SetAttribute("Tired", true)
	end
	if guard.tired and now < guard.tired then
		guard.humanoid:MoveTo(guard.root.Position)
		return true
	elseif guard.tired then
		guard.tired = nil
		guard.model:SetAttribute("Tired", nil)
	end
	return false
end

-- longe do posto e sem ninguém para perseguir: está voltando. De um canto sem saída não volta nunca: aí vai direto para lá (true)
local function strayed(guard: Guard, now: number, away: number): boolean
	if away <= AI.PatrolRadius + 1 then
		guard.astray = nil
		return false
	end
	local since = guard.astray or now
	guard.astray = since
	if now - since < AI.Astray then
		return false
	end
	guard.model:PivotTo(guard.spawnCF)
	guard.root.AssemblyLinearVelocity = Vector3.zero
	guard.astray, guard.waypoints, guard.patrolGoal = nil, nil, nil
	guard.lastPos = guard.root.Position
	return true
end

local function stepGuard(guard: Guard, now: number, alarms: { [string]: boolean })
	local def = Config.Guards[guard.kind]
	if guard.knocked then
		if now >= guard.downUntil and not guard.leaving then
			recoverGuard(guard)
		elseif guard.back then
			stepBack(guard, now)
		elseif now >= guard.sitUntil then
			rise(guard, now)
		end
		return
	end
	if guard.arrive then
		if now < guard.arrive then
			guard.humanoid:MoveTo(guard.root.Position)
			return
		end
		guard.arrive = nil
		guard.model:SetAttribute("Arrive", nil)
	end
	if guard.slipUntil then
		if now < guard.slipUntil then
			return
		end
		guard.slipUntil = nil
		guard.root.Anchored = false
		giveToServer(guard.root)
		guard.waypoints = nil
		guard.lastPos = guard.root.Position
		guard.lastMoveAt = now
	end
	if guard.gloat then
		if now < guard.gloat then
			guard.humanoid:MoveTo(guard.root.Position)
			return
		end
		guard.gloat = nil
		guard.model:SetAttribute("Gloat", nil)
	end
	local alarm = alarms[guard.shopId] == true
	if guard.extra and not alarm then -- o alarme acabou
		leave(guard, now)
		return
	end
	local root = guard.root
	if alarm and not guard.wasAlarm and def.Damage <= 0 then
		shout(guard) -- o pasteleiro só grita (uma vez por alarme)
	end
	guard.wasAlarm = alarm

	-- passou da guia (empurrão, por exemplo): solta o alvo e volta para o posto
	local away = flatDist(root.Position, guard.post)
	if away > Config.GuardAI.LeashRadius then
		guard.attacker = nil
		guard.model:SetAttribute("Chasing", false)
		if puff(guard, now) or strayed(guard, now, away) then
			return
		end
		pace(guard, AI.ReturnSpeed)
		if not pushDoor(guard, guard.post, now) then
			moveToward(guard, guard.post, now)
		end
		return
	end

	local target, targetRoot = nil, nil
	if def.Damage > 0 then
		target, targetRoot = pickTarget(guard, now, alarm)
	end
	guard.model:SetAttribute("Chasing", target ~= nil)
	if target then
		chasedNow[target] = true
	end
	if def.Sight and target and targetRoot then
		guard.sawAt = now
		if not guard.awake then
			guard.awake = now
			guard.model:SetAttribute("Awake", true)
		end
		if now - (guard.awake :: number) < def.Wake then -- o susto: vira para a pessoa e leva um instante para sair do lugar
			guard.humanoid:MoveTo(root.Position)
			turnTo(root, targetRoot.Position)
			return
		end
	elseif guard.awake and now - guard.sawAt > Config.GuardAI.AttackerMemory then
		guard.awake = nil
		guard.model:SetAttribute("Awake", false)
	end

	if target and targetRoot then
		guard.patrolGoal, guard.astray = nil, nil
		guard.ranSince = guard.ranSince or now
		if guard.tired then
			guard.tired = nil
			guard.model:SetAttribute("Tired", nil)
		end
		pace(guard, def.Speed)
		if pushDoor(guard, targetRoot.Position, now) then
			return
		end
		local goal = targetRoot.Position
		-- nunca persegue além da guia: o ponto de chegada fica dentro do raio
		local offset = flat(goal - guard.post)
		local limit = Config.GuardAI.LeashRadius - 3
		if offset.Magnitude > limit then
			local clamped = guard.post + offset.Unit * limit
			goal = Vector3.new(clamped.X, goal.Y, clamped.Z)
		end
		local dist = (targetRoot.Position - root.Position).Magnitude
		if dist <= Config.GuardAI.AttackReach then
			guard.humanoid:MoveTo(root.Position)
			-- só bate sem parede no meio (do peito dele até o do alvo)
			if now >= guard.nextAttack and clearLine(root.Position, targetRoot.Position, nil, target.Character) then
				guard.nextAttack = now + def.Cooldown
				local combat = Registry.Combat
				if combat and combat.DamagePlayer(target, def.Damage, nil, def.By or "guard") then
					effect("Hit_Guard", targetRoot.Position, { by = guard.model, on = target.Character })
					local gloat = def.Gloat or if guard.crafted then AI.Gloat else nil
					if gloat and target.Character and target.Character:GetAttribute("Knocked") == true then -- derrubou: fica por cima, olhando
						guard.gloat, guard.ranSince = now + gloat, nil
						guard.model:SetAttribute("Gloat", true)
						turnTo(root, targetRoot.Position)
					end
				end
			end
		else
			moveToward(guard, goal, now)
		end
		return
	end

	if puff(guard, now) or strayed(guard, now, away) then
		return
	end
	if def.Still then -- sem alvo: volta ao posto e fica lá, olhando para onde nasceu olhando
		if away > 2.2 then
			pace(guard, AI.ReturnSpeed)
			moveToward(guard, guard.post, now)
		elseif root.CFrame.LookVector:Dot(guard.spawnCF.LookVector) < 0.98 then
			guard.humanoid:MoveTo(root.Position)
			root.CFrame = guard.spawnCF.Rotation + root.Position
		end
		return
	end

	-- sem alvo: volta ao posto e passeia por perto
	local goal = guard.patrolGoal
	pace(guard, if away > AI.PatrolRadius + 1 then math.max(AI.ReturnSpeed, def.Patrol or 0) else def.Patrol or AI.PatrolSpeed)
	if goal == nil then
		if away > Config.GuardAI.PatrolRadius + 1 then
			goal = guard.post
		elseif now >= guard.nextPatrol then
			local angle = rng:NextNumber(0, math.pi * 2)
			local radius = Config.GuardAI.PatrolRadius * math.sqrt(rng:NextNumber())
			goal = guard.post + Vector3.new(math.cos(angle) * radius, 0, math.sin(angle) * radius)
			guard.patrolGoal = goal
		end
	end
	if goal == guard.post and pushDoor(guard, goal, now) then
		return -- voltando para o posto com a porta fechada no caminho
	end
	if goal then
		moveToward(guard, goal, now)
		if flatDist(root.Position, goal) < 2 or now > guard.nextPatrol + 8 then
			guard.patrolGoal = nil
			guard.nextPatrol = now + rng:NextNumber(Config.GuardAI.PatrolPause[1], Config.GuardAI.PatrolPause[2])
			guard.humanoid:MoveTo(root.Position)
		end
	end
end

-- animação pela velocidade no chão (o mesmo laço da IA, sem laço por segurança)
local function animateGuard(guard: Guard)
	local v = guard.root.AssemblyLinearVelocity
	local current = if guard.anim then guard.anim.pose else nil
	local pose, rate = GuardPose.Pick(Config.Animations.Guard, Vector3.new(v.X, 0, v.Z).Magnitude, guard.knocked and not guard.back, current)
	GuardBody.SetPose(guard.anim, pose, rate)
end

---------------------------------------------------------------------
-- Câmeras (reforço pela porta dos fundos)
---------------------------------------------------------------------

local function spawnExtra(shop: Shop)
	local door = shop.backDoor
	if not door then
		return
	end
	local count = 0
	for _, g in guards do
		if g.shopId == shop.id and g.extra and not (g.leaving and g.back) then -- (o derrubado conta até levantar: aí já está de saída)
			count += 1
		end
	end
	if count + shop.pendingExtras >= Config.Cameras.MaxExtra then
		return
	end
	local at, dir = backDoorSpot(shop, AI.Extra.Step)
	if not (at and dir) then
		return
	end
	shop.extras += 1
	local cf = spawnCFrame(at.X, at.Y, at.Z, at + dir)
	local name = shop.id .. "_Extra" .. shop.extras
	-- o corpo R15 é pedido ao Roblox (pode ceder): monta fora do laço da IA, contando como pendente até nascer
	shop.pendingExtras += 1
	task.spawn(function()
		local ok, guard = pcall(spawnGuard, shop.id, name, "Eletronicos", cf, true, {
			At = cf,
			Open = function(out: boolean)
				effect("BackDoor", door, { out = out })
			end,
		})
		shop.pendingExtras -= 1
		if not ok then
			warn("[Guards] reforço " .. name .. " falhou:", guard)
		end
	end)
end

local function stepCameras(now: number, alarms: { [string]: boolean })
	for _, shop in shops do
		local alarm = alarms[shop.id] == true and not (Registry.Clima and Registry.Clima.Dark()) -- no apagão a câmera não funciona
		for _, cam in shop.cameras do
			if not alarm then
				if next(cam.seen) ~= nil then
					table.clear(cam.seen)
				end
			else
				local look = cam.part.CFrame.LookVector
				local origin = cam.part.Position + look * 1.3 -- na frente do corpo da câmera
				local cosHalf = math.cos(math.rad(Config.Cameras.Cone / 2))
				for _, player in Players:GetPlayers() do
					local root = rootOf(player)
					local visible = false
					if root and not playerKnocked(player) and not (escapeState(player)) then
						local delta = root.Position - origin
						local dist = delta.Magnitude
						if dist <= Config.Cameras.Range and dist > 0.1 and delta.Unit:Dot(look) >= cosHalf then
							visible = clearLine(origin, root.Position, { shop.model:FindFirstChild("Cameras") :: Instance }, player.Character)
						end
					end
					if visible then
						local since = cam.seen[player]
						if not since then
							cam.seen[player] = now
						elseif now - since >= Config.Cameras.SeeTime then
							spawnExtra(shop)
							cam.seen[player] = now -- recomeça a contar
						end
					else
						cam.seen[player] = nil
					end
				end
			end
			local spotting = next(cam.seen) ~= nil
			if spotting ~= cam.spotting then
				cam.spotting = spotting
				cam.part:SetAttribute("Spotting", spotting) -- confiável: a tela apaga o cone se o "desligou" se perder
				effect("CameraSpot", cam.part, { on = spotting })
			end
		end
	end
end

---------------------------------------------------------------------
-- Lasers (Joalheria)
---------------------------------------------------------------------

local function paintLaser(strip: BasePart, on: boolean)
	strip:SetAttribute("On", on)
	strip.Material = Enum.Material.Neon
	strip.Color = Color3.fromRGB(255, 40, 60)
	strip.Transparency = if on then 0 else Config.Lasers.OffTransparency
	effect("Laser", strip, { on = on })
end

-- um passo do laço dos lasers; state = { on, nextToggle }
local function laserStep(shop: Shop, state: { on: boolean, nextToggle: number })
	local now = os.clock()
	local dark = Registry.Clima ~= nil and Registry.Clima.Dark() -- no apagão o laser fica desligado
	if (dark and state.on) or (not dark and now >= state.nextToggle) then
		state.nextToggle = now + Config.Lasers.Period
		state.on = not state.on
		table.clear(laserHit) -- cada ativação queima cada jogador uma vez só
		for _, strip in shop.lasers do
			paintLaser(strip, state.on)
		end
	end
	if not state.on then
		return
	end
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if root and not laserHit[player] and not playerKnocked(player) and not (Registry.Hacker and Registry.Hacker.Busy(player)) then
			for _, strip in shop.lasers do
				local p = strip.CFrame:PointToObjectSpace(root.Position)
				local half = strip.Size / 2
				if
					math.abs(p.X) <= half.X + Config.Lasers.Margin
					and math.abs(p.Z) <= half.Z + Config.Lasers.Margin
					and p.Y >= -1
					and p.Y <= Config.Lasers.Height
				then
					laserHit[player] = true
					if Registry.Combat then
						Registry.Combat.DamagePlayer(player, Config.Lasers.Damage, nil, "guard")
					end
					if Registry.Shops then
						Registry.Shops.StartAlarm(shop.id)
					end
					break
				end
			end
		end
	end
end

local function laserLoop(shop: Shop)
	for _, strip in shop.lasers do
		pcall(paintLaser, strip, false)
	end
	local state = { on = false, nextToggle = os.clock() + Config.Lasers.Period }
	while shop.model.Parent do
		task.wait(0.1)
		local ok, err = pcall(laserStep, shop, state) -- um erro não mata o laço
		if not ok then
			warn("[Guards] erro nos lasers de " .. shop.id .. ":", err)
		end
	end
end

---------------------------------------------------------------------
-- Início
---------------------------------------------------------------------

-- os seguranças de agora, para a fuga: { Model, Root, Down, Harmless (o pasteleiro só grita), System }
function Guards.Bodies(): { any }
	local list = {}
	for model, guard in guards do
		if model.Parent and guard.root.Parent then
			table.insert(list, {
				Model = model,
				Root = guard.root,
				Down = guard.knocked or guard.slipUntil ~= nil,
				Harmless = Config.Guards[guard.kind].Damage <= 0,
				System = Guards,
			})
		end
	end
	return list
end

-- larga o jogador agora (a fuga, ou ele saiu do jogo)
function Guards.Forget(player: Player)
	for _, guard in guards do
		if guard.attacker == player then
			guard.attacker = nil
			guard.waypoints = nil
		end
	end
	for _, shop in shops do
		for _, cam in shop.cameras do
			cam.seen[player] = nil
		end
	end
	chasedNow[player] = nil
	Chase.Report("guards", chasedNow)
end

function Guards.OnPlayerRemoving(player: Player)
	Guards.Forget(player)
	laserHit[player] = nil
	Chase.OnPlayerRemoving(player)
end

local function setupShop(model: Model, prey: (() -> { Player })?)
	local id = model:GetAttribute("ShopId")
	if type(id) ~= "string" then
		return
	end
	local register = model:FindFirstChild("Register")
	local door = model:FindFirstChild("BackDoor")
	local shop: Shop = {
		id = id,
		model = model,
		register = if register and register:IsA("BasePart") then register else nil,
		backDoor = if door and door:IsA("BasePart") then door else nil,
		prey = prey,
		extras = 0,
		pendingExtras = 0,
		cameras = {},
		lasers = {},
	}
	shops[id] = shop

	local posts = model:FindFirstChild("GuardPosts")
	if posts then
		for _, post in posts:GetChildren() do
			local kind = post:GetAttribute("Kind")
			if post:IsA("BasePart") and type(kind) == "string" then
				-- olha para o caixa, ou para onde o posto dele olha (atributo Facing: os robôs do Banco recebem quem entra)
				local face = if post:GetAttribute("Facing") == true then post.Position + post.CFrame.LookVector else shop.register and shop.register.Position
				local cf = spawnCFrame(post.Position.X, post.Position.Y - post.Size.Y / 2, post.Position.Z, face)
				local name = id .. "_" .. post.Name
				-- o corpo R15 é pedido ao Roblox (pode ceder): cada um na sua thread, sem segurar o resto
				task.spawn(function()
					local ok, err = pcall(spawnGuard, id, name, kind, cf, false)
					if not ok then
						warn("[Guards] segurança " .. name .. " falhou:", err)
					end
				end)
			end
		end
	end

	local cams = model:FindFirstChild("Cameras")
	if cams then
		for _, part in cams:GetChildren() do
			if part:IsA("BasePart") then
				if shop.register then
					part.CFrame = CFrame.lookAt(part.Position, shop.register.Position) -- aponta para o caixa
					-- a lente vermelha (Lens<n> no modelo da loja, n = atributo Camera) vai junto: na frente (-Z) da
					-- câmera, olhando para o caixa; é enfeite (sem colisão, fora dos raios)
					local n = part:GetAttribute("Camera")
					local lens = if n ~= nil then model:FindFirstChild("Lens" .. tostring(n)) else nil
					if lens and lens:IsA("BasePart") then
						lens.CFrame = part.CFrame * CFrame.new(0, 0, -(part.Size.Z + lens.Size.Y) / 2) * CFrame.Angles(math.rad(90), 0, 0)
						lens.CanCollide = false
						lens.CanQuery = false
					end
				end
				table.insert(shop.cameras, { part = part, seen = {}, spotting = false })
			end
		end
	end

	local lasers = model:FindFirstChild("Lasers")
	if lasers then
		for _, strip in lasers:GetChildren() do
			if strip:IsA("BasePart") then
				table.insert(shop.lasers, strip)
			end
		end
		if #shop.lasers > 0 then
			task.spawn(laserLoop, shop)
		end
	end
end

-- um lugar fora de Workspace.Shops com seguranças nos GuardPosts dele (o Banco Cofrão). prey = quem eles podem pegar agora: só esses, com ou
-- sem alarme, e só enquanto estiverem na lista
Guards.AddShop = setupShop

-- um segurança contratado, fora das lojas (os da casa de cada um): nasce em cf (o ponto no chão, virado para onde ele olha), só pega quem `prey` diz e
-- leva os atributos `marks`. O corpo é pedido ao Roblox e pode demorar: dispensado nesse meio tempo, some quando fica pronto.
-- Com door (o chão em frente à porta da rua, olhando para a sala) ele chega por ela e anda até o posto; o que estava lá vai embora por ela primeiro
local OUT = "_sai"

function Guards.Hire(id: string, kind: string, cf: CFrame, prey: () -> { Player }, marks: { [string]: any }, door: CFrame?)
	local exit: Exit?, wait = nil, 0
	if door then
		exit = {
			At = door,
			Open = function(out: boolean)
				effect("HomeDoor", door.Position, { out = out })
			end,
		}
		for _, guard in guards do
			if guard.shopId == id then
				guard.shopId, guard.exit = id .. OUT, exit
				for name in marks do
					guard.model:SetAttribute(name, nil)
				end
				leave(guard, os.clock())
				wait = Config.HomeGuards.Guard.Door.Swap
			end
		end
	else
		Guards.Fire(id)
	end
	local shop: Shop = {
		id = id, model = folder :: any, register = nil, backDoor = nil, prey = prey, marks = marks, extras = 0, pendingExtras = 0, cameras = {}, lasers = {},
	}
	shops[id] = shop
	task.spawn(function()
		if wait > 0 then
			task.wait(wait)
			if shops[id] ~= shop then
				return
			end
		end
		local ok, err = pcall(station, id, id .. "_Posto", kind, cf, false, exit)
		if not ok then
			warn("[Guards] segurança contratado " .. id .. " falhou:", err)
		end
	end)
end

function Guards.Fire(id: string)
	shops[id] = nil
	for _, guard in table.clone(guards) do
		if guard.shopId == id or guard.shopId == id .. OUT then
			removeGuard(guard)
		end
	end
end

-- um passo do laço único: todos os seguranças (IA e animação) e as câmeras. Seguranças que ainda estão sendo
-- montados só entram no laço quando nascem (spawnGuard põe em `guards` no fim).
local function aiStep()
	local now = os.clock()
	table.clear(chasedNow)
	local alarms: { [string]: boolean } = {}
	for id in shops do
		local okAlarm, on = pcall(function()
			return Registry.Shops ~= nil and Registry.Shops.AlarmOn(id)
		end)
		alarms[id] = okAlarm and on == true
	end
	for _, guard in guards do
		if guard.model.Parent then
			local ok, err = pcall(stepGuard, guard, now, alarms)
			if not ok then
				warn("[Guards] erro na IA de " .. guard.model.Name .. ":", err)
			end
			if guard.anim and guard.model.Parent and not guard.slipUntil then
				local okAnim, errAnim = pcall(animateGuard, guard)
				if not okAnim then
					warn("[Guards] erro na animação de " .. guard.model.Name .. ":", errAnim)
				end
			end
		else
			guards[guard.model] = nil
		end
	end
	-- Chased (C-4): o Chase é o único dono do atributo; aqui só se informa quem algum segurança tem como alvo neste passo
	-- (quem saiu do jogo já saiu do chasedNow pelo OnPlayerRemoving; quem nasceu de novo perdeu o alvo: validTarget).
	Chase.Report("guards", chasedNow)
	local ok, err = pcall(stepCameras, now, alarms)
	if not ok then
		warn("[Guards] erro nas câmeras:", err)
	end
end

-- Não cede: o laço começa já (vazio) e as lojas e os corpos dos seguranças são montados em outras threads, para o
-- Main ligar os outros sistemas (Invasion, Tutorial) e a entrada dos jogadores sem esperar pelo Roblox.
function Guards.Init()
	folder = Workspace:FindFirstChild("Guards") :: Folder
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = "Guards"
		folder.Parent = Workspace
	end

	GuardBody.OnFail(rebuild)
	-- um laço só para todos os seguranças e câmeras
	task.spawn(function()
		while true do
			task.wait(Config.GuardAI.Tick)
			aiStep()
		end
	end)

	task.spawn(function()
		local shopsFolder = Workspace:WaitForChild("Shops", 10)
		if not shopsFolder then
			warn("[Guards] Workspace.Shops não existe")
			return
		end
		for _, child in shopsFolder:GetChildren() do
			if child:IsA("Model") then
				local ok, err = pcall(setupShop, child)
				if not ok then
					warn("[Guards] " .. child.Name .. " falhou:", err)
				end
			end
		end
	end)
end

return Guards
