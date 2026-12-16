--[[
	Guards: seguranças, câmeras e lasers dos estabelecimentos (GDD 7.3).
	- Um segurança por GuardPost (Workspace.Guards.<Loja>_<Post>), com IsGuard, Kind, Health, Knocked, Chasing.
	- Um laço só (a cada Config.GuardAI.Tick) cuida de todos: patrulha em volta do posto; com alarme ou depois
	  de apanhar, persegue sem passar de LeashRadius do posto. Caminho (PathfindingService) só quando o
	  caminho direto está bloqueado, em outra thread e com intervalo mínimo.
	- Vida zero: nocaute (tonto, parado, ancorado) por DownTime e volta cheio no posto. Reforço (Extra) só some.
	- Câmeras (Eletronicos): com alarme, jogador no cone por SeeTime traz um reforço pela BackDoor.
	- Lasers (Joalheria): ligam/desligam a cada Period; pisar num ligado tira fôlego e liga o alarme.
	Violência Leve: o Humanoid do segurança nunca morre.
]]

local PathfindingService = game:GetService("PathfindingService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Registry = require(script.Parent.Registry)

local Guards = {}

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
	lastPos: Vector3,
	lastMoveAt: number,
}

type Shop = {
	id: string,
	model: Model,
	register: BasePart?,
	backDoor: BasePart?,
	extras: number, -- contador só para dar nome
	cameras: { Camera },
	lasers: { BasePart },
}

type Camera = { part: BasePart, seen: { [Player]: number }, spotting: boolean }

local rng = Random.new()
local guards: { [Model]: Guard } = {}
local shops: { [string]: Shop } = {}
local folder: Folder
local laserHit: { [Player]: boolean } = {}

local UNIFORM = {
	Pasteleiro = { shirt = Color3.fromRGB(250, 250, 250), pants = Color3.fromRGB(235, 235, 240), hat = Color3.fromRGB(255, 255, 255) },
	SalvaVidas = { shirt = Color3.fromRGB(255, 205, 40), pants = Color3.fromRGB(225, 50, 50), hat = Color3.fromRGB(225, 50, 50) },
	Posto = { shirt = Color3.fromRGB(60, 110, 190), pants = Color3.fromRGB(50, 55, 70), hat = Color3.fromRGB(40, 70, 130) },
	Eletronicos = { shirt = Color3.fromRGB(45, 45, 60), pants = Color3.fromRGB(30, 30, 40), hat = Color3.fromRGB(163, 91, 255) },
	Joalheria = { shirt = Color3.fromRGB(30, 30, 36), pants = Color3.fromRGB(20, 20, 26), hat = Color3.fromRGB(255, 200, 61) },
}
local SKIN = { Color3.fromRGB(255, 205, 170), Color3.fromRGB(198, 140, 100), Color3.fromRGB(160, 105, 70), Color3.fromRGB(110, 70, 45) }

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
-- Corpo
---------------------------------------------------------------------

local function buildBody(name: string, kind: string): Model
	local uniform = UNIFORM[kind] or UNIFORM.Posto
	local skin = SKIN[rng:NextInteger(1, #SKIN)]
	local model = Instance.new("Model")
	model.Name = name
	local function part(partName: string, size: Vector3, offset: Vector3, color: Color3, shape: Enum.PartType?): Part
		local p = Instance.new("Part")
		p.Name = partName
		p.Size = size
		p.Color = color
		p.Material = Enum.Material.SmoothPlastic
		p.TopSurface = Enum.SurfaceType.Smooth
		p.BottomSurface = Enum.SurfaceType.Smooth
		if shape then
			p.Shape = shape
		end
		p.CFrame = CFrame.new(offset)
		p.CanCollide = false
		p.Massless = true
		p.Parent = model
		return p
	end
	local root = part("HumanoidRootPart", Vector3.new(2, 2, 1), Vector3.new(0, 3, 0), uniform.shirt)
	root.Transparency = 1
	root.CanCollide = true
	root.Massless = false
	local parts = {
		part("Torso", Vector3.new(2, 2, 1), Vector3.new(0, 3, 0), uniform.shirt),
		part("Head", Vector3.new(1.2, 1.2, 1.2), Vector3.new(0, 4.6, 0), skin),
		part("Left Arm", Vector3.new(1, 2, 1), Vector3.new(-1.5, 3, 0), uniform.shirt),
		part("Right Arm", Vector3.new(1, 2, 1), Vector3.new(1.5, 3, 0), uniform.shirt),
		part("Left Leg", Vector3.new(1, 2, 1), Vector3.new(-0.5, 1, 0), uniform.pants),
		part("Right Leg", Vector3.new(1, 2, 1), Vector3.new(0.5, 1, 0), uniform.pants),
	}
	if kind == "Pasteleiro" then
		table.insert(parts, part("HatBand", Vector3.new(1.4, 0.5, 1.4), Vector3.new(0, 5.35, 0), uniform.hat))
		table.insert(parts, part("HatPuff", Vector3.new(2, 1.6, 2), Vector3.new(0, 6.2, 0), uniform.hat, Enum.PartType.Ball))
	else
		table.insert(parts, part("Cap", Vector3.new(1.4, 0.4, 1.4), Vector3.new(0, 5.35, 0), uniform.hat))
		table.insert(parts, part("Badge", Vector3.new(0.5, 0.5, 0.1), Vector3.new(0.5, 3.4, -0.55), Color3.fromRGB(255, 200, 61)))
	end
	for _, p in parts do
		local weld = Instance.new("WeldConstraint")
		weld.Part0 = root
		weld.Part1 = p
		weld.Parent = p
	end
	local humanoid = Instance.new("Humanoid")
	humanoid.RigType = Enum.HumanoidRigType.R15
	-- Corpo de peças soldadas (sem Motor6D): o Humanoid R15 paira com o centro da raiz a
	-- HipHeight + raiz.Size.Y/2 do chão. As pernas descem 3 studs do centro da raiz (centro em -2,
	-- altura 2), então HipHeight + 1 = 3 => HipHeight = 2 e os pés ficam no chão.
	humanoid.HipHeight = 3 - root.Size.Y / 2
	humanoid.Parent = model
	model.PrimaryPart = root
	return model
end

-- Usa ReplicatedStorage.Models3D.<Kind> se existir (precisa de HumanoidRootPart)
local function makeBody(name: string, kind: string): Model
	local models = ReplicatedStorage:FindFirstChild("Models3D")
	local template = models and models:FindFirstChild(kind)
	if template and template:IsA("Model") and template:FindFirstChild("HumanoidRootPart") then
		local clone = template:Clone()
		clone.Name = name
		for _, d in clone:GetDescendants() do
			if d:IsA("BasePart") then
				d.Anchored = false
				if d.Name ~= "HumanoidRootPart" then
					d.CanCollide = false
					d.Massless = true
				end
			end
		end
		if not clone:FindFirstChildOfClass("Humanoid") then
			Instance.new("Humanoid").Parent = clone
		end
		clone.PrimaryPart = clone:FindFirstChild("HumanoidRootPart") :: BasePart
		return clone
	end
	return buildBody(name, kind)
end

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

local function spawnGuard(shopId: string, name: string, kind: string, cf: CFrame, extra: boolean): Guard?
	local def = Config.Guards[kind]
	if not def then
		return nil
	end
	local model = makeBody(name, kind)
	local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	local root = model.PrimaryPart :: BasePart
	humanoid.MaxHealth = math.huge -- Violência Leve: o Humanoid nunca morre; a vida é o atributo Health
	humanoid.Health = math.huge
	humanoid.BreakJointsOnDeath = false
	humanoid.RequiresNeck = false
	humanoid.WalkSpeed = def.Speed
	humanoid.NameDisplayDistance = 0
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
	-- raiz exatamente em chão + HipHeight + raiz.Size.Y/2
	cf = cf * CFrame.new(0, humanoid.HipHeight + root.Size.Y / 2, 0)
	model:PivotTo(cf)
	model.Parent = folder
	giveToServer(root)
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
		lastPos = root.Position,
		lastMoveAt = now,
	}
	guards[model] = guard
	return guard
end

local function removeGuard(guard: Guard)
	guards[guard.model] = nil
	guard.model:Destroy()
end

---------------------------------------------------------------------
-- Nocaute e volta
---------------------------------------------------------------------

local function knockGuard(guard: Guard)
	if guard.knocked then
		return
	end
	local now = os.clock()
	guard.knocked = true
	guard.attacker = nil
	guard.waypoints = nil
	guard.downUntil = now + (if guard.extra then Config.GuardAI.ExtraDownDelay else Config.GuardAI.DownTime)
	guard.model:SetAttribute("Knocked", true)
	guard.model:SetAttribute("Chasing", false)
	guard.humanoid:MoveTo(guard.root.Position)
	guard.root.AssemblyLinearVelocity = Vector3.zero
	guard.root.Anchored = true
	effect("Dizzy", guard.model)
end

local function recoverGuard(guard: Guard)
	local maxHealth = guard.model:GetAttribute("MaxHealth")
	guard.model:SetAttribute("Health", if type(maxHealth) == "number" then maxHealth else Config.Guards[guard.kind].Health)
	guard.model:PivotTo(guard.spawnCF) -- ainda ancorado: volta para o posto
	guard.root.AssemblyLinearVelocity = Vector3.zero
	guard.root.Anchored = false
	giveToServer(guard.root)
	guard.knocked = false
	guard.lastPos = guard.root.Position
	guard.lastMoveAt = os.clock()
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
		local waypoints: { PathWaypoint }? = nil
		local ok = pcall(function()
			local path = PathfindingService:CreatePath({ AgentRadius = 2, AgentHeight = 5, AgentCanJump = true, WaypointSpacing = 8 })
			path:ComputeAsync(guard.root.Position, goal)
			if path.Status == Enum.PathStatus.Success then
				waypoints = path:GetWaypoints()
			end
		end)
		guard.pathBusy = false
		if ok and guard.model.Parent and not guard.knocked then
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
	-- travado (não saiu do lugar): pula e libera um cálculo de caminho
	if now - guard.lastMoveAt >= Config.GuardAI.StuckTime then
		if (pos - guard.lastPos).Magnitude < 1 then
			humanoid.Jump = true
			guard.nextPath = 0
			guard.waypoints = nil
		end
		guard.lastPos = pos
		guard.lastMoveAt = now
	end
	local blocked = not clearLine(pos + Vector3.new(0, -1, 0), Vector3.new(goal.X, pos.Y - 1, goal.Z), nil, nil)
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
	local wp = waypoints[guard.wpIndex]
	if not wp then
		guard.waypoints = nil
		humanoid:MoveTo(goal)
		return
	end
	if flatDist(wp.Position, pos) < 3 then
		guard.wpIndex += 1
		wp = waypoints[guard.wpIndex]
		if not wp then
			guard.waypoints = nil
			humanoid:MoveTo(goal)
			return
		end
	end
	if wp.Action == Enum.PathWaypointAction.Jump then
		humanoid.Jump = true
	end
	humanoid:MoveTo(wp.Position)
end

---------------------------------------------------------------------
-- Alvo
---------------------------------------------------------------------

local function validTarget(guard: Guard, player: Player): BasePart?
	if not player.Parent or playerKnocked(player) then
		return nil
	end
	local root = rootOf(player)
	if root and flatDist(root.Position, guard.post) <= Config.GuardAI.LeashRadius then
		return root
	end
	return nil
end

local function pickTarget(guard: Guard, now: number, alarm: boolean): (Player?, BasePart?)
	local attacker = guard.attacker
	if attacker then
		local root = if now < guard.attackerUntil then validTarget(guard, attacker) else nil
		if root then
			return attacker, root
		end
		guard.attacker = nil
	end
	if not alarm then
		return nil, nil
	end
	local best, bestRoot, bestDist = nil, nil, Config.GuardAI.ChaseRadius
	for _, player in Players:GetPlayers() do
		local root = validTarget(guard, player)
		if root then
			local dist = (root.Position - guard.root.Position).Magnitude
			if dist <= bestDist then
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

local function stepGuard(guard: Guard, now: number, alarms: { [string]: boolean })
	local def = Config.Guards[guard.kind]
	if guard.knocked then
		if now >= guard.downUntil then
			if guard.extra then
				removeGuard(guard)
			else
				recoverGuard(guard)
			end
		end
		return
	end
	local alarm = alarms[guard.shopId] == true
	if guard.extra and not alarm then
		removeGuard(guard) -- reforço some quando o alarme acaba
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
		moveToward(guard, guard.post, now)
		return
	end

	local target, targetRoot = nil, nil
	if def.Damage > 0 then
		target, targetRoot = pickTarget(guard, now, alarm)
	end
	guard.model:SetAttribute("Chasing", target ~= nil)

	if target and targetRoot then
		guard.patrolGoal = nil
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
			if now >= guard.nextAttack then
				guard.nextAttack = now + def.Cooldown
				local combat = Registry.Combat
				if combat and combat.DamagePlayer(target, def.Damage, nil) then
					effect("Hit_Guard", targetRoot.Position)
				end
			end
		else
			moveToward(guard, goal, now)
		end
		return
	end

	-- sem alvo: volta ao posto e passeia por perto
	local goal = guard.patrolGoal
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
	if goal then
		moveToward(guard, goal, now)
		if flatDist(root.Position, goal) < 2 or now > guard.nextPatrol + 8 then
			guard.patrolGoal = nil
			guard.nextPatrol = now + rng:NextNumber(Config.GuardAI.PatrolPause[1], Config.GuardAI.PatrolPause[2])
			guard.humanoid:MoveTo(root.Position)
		end
	end
end

---------------------------------------------------------------------
-- Câmeras (reforço pela porta dos fundos)
---------------------------------------------------------------------

local function spawnExtra(shop: Shop)
	local door, register = shop.backDoor, shop.register
	if not door then
		return
	end
	local count = 0
	for _, g in guards do
		if g.shopId == shop.id and g.extra then
			count += 1
		end
	end
	if count >= Config.Cameras.MaxExtra then
		return
	end
	shop.extras += 1
	local inward = if register then flat(register.Position - door.Position) else Vector3.zero
	local dir = if inward.Magnitude > 0.1 then inward.Unit else Vector3.new(0, 0, 1)
	local at = door.Position + dir * 4
	local cf = spawnCFrame(at.X, door.Position.Y - door.Size.Y / 2, at.Z, if register then register.Position else nil)
	spawnGuard(shop.id, shop.id .. "_Extra" .. shop.extras, "Eletronicos", cf, true)
end

local function stepCameras(now: number, alarms: { [string]: boolean })
	for _, shop in shops do
		local alarm = alarms[shop.id] == true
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
					if root and not playerKnocked(player) then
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
	if now >= state.nextToggle then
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
		if root and not laserHit[player] and not playerKnocked(player) then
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
						Registry.Combat.DamagePlayer(player, Config.Lasers.Damage, nil)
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

function Guards.OnPlayerRemoving(player: Player)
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
	laserHit[player] = nil
end

local function setupShop(model: Model)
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
		extras = 0,
		cameras = {},
		lasers = {},
	}
	shops[id] = shop

	local posts = model:FindFirstChild("GuardPosts")
	if posts then
		for _, post in posts:GetChildren() do
			local kind = post:GetAttribute("Kind")
			if post:IsA("BasePart") and type(kind) == "string" then
				local cf = spawnCFrame(post.Position.X, post.Position.Y - post.Size.Y / 2, post.Position.Z, shop.register and shop.register.Position)
				spawnGuard(id, id .. "_" .. post.Name, kind, cf, false)
			end
		end
	end

	local cams = model:FindFirstChild("Cameras")
	if cams then
		for _, part in cams:GetChildren() do
			if part:IsA("BasePart") then
				if shop.register then
					part.CFrame = CFrame.lookAt(part.Position, shop.register.Position) -- aponta para o caixa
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

function Guards.Init()
	folder = Workspace:FindFirstChild("Guards") :: Folder
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = "Guards"
		folder.Parent = Workspace
	end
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

	-- um laço só para todos os seguranças e câmeras
	task.spawn(function()
		while true do
			task.wait(Config.GuardAI.Tick)
			local now = os.clock()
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
				else
					guards[guard.model] = nil
				end
			end
			local ok, err = pcall(stepCameras, now, alarms)
			if not ok then
				warn("[Guards] erro nas câmeras:", err)
			end
		end
	end)
end

return Guards
