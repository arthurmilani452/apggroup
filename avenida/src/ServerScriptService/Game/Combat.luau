--[[
	Combat: fôlego, nocaute e armas (GDD 9 e 10). O servidor decide tudo; o cliente só pede "ataquei" (Attack).
	- Fôlego nos atributos do personagem (Stamina, MaxStamina, LastHit). Zerou: nocaute (Knocked) sem sangue e sem morte.
	- Attack(weaponId, aimPoint?): confere dono da arma, ferramenta na mão, intervalo, carga, nocaute; corpo a corpo usa
	  cone + linha de visão; arma de longe usa raycast a partir da cabeça. Alvos: jogadores, seguranças (IsGuard), portões (GatePlot) e o
	  carro-forte (Game/Armored: ele diz onde está e conta as pancadas).
	- Empurrão: em jogador, quem aplica é o cliente da vítima (Event "Knockback"); em segurança, o servidor.
	- As três de zoeira: a Lança-Rede prende as pernas (o atributo Netted; a velocidade 0 vem do Pace, e no policial, no segurança e no cachorro é o mesmo parado da
	  casca de banana) e quem saiu dela fica um tempo sem poder ser preso (CombatRules.Net); a Escopeta de Espuma abre em leque e dá um coice em quem atira; o maço da
	  Bazuca de Grana estoura onde bate e pega quem está em volta.
	- Degrau: a ferramenta leva o Star (o minério, de 1 a 8) e o personagem leva o Fist (o do punho: a luva que as telas desenham).
	- Segurança e portão: Combat.DamageGuard baixa o atributo Health e avisa o Guards; o portão vai para o Invasion.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local CombatRules = require(ReplicatedStorage.Shared.CombatRules)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local WeaponBuilder = require(ReplicatedStorage.Shared.WeaponBuilder)
local Pace = require(script.Parent.Pace)
local Registry = require(script.Parent.Registry)

local Combat = {}

type Mag = { ammo: number, reloadUntil: number }

local lastAttack: { [Player]: { [string]: number } } = {} -- os.clock do último golpe, por arma
local mags: { [Player]: Mag } = {} -- carregador da Pistola
local knockSerial: { [Player]: number } = {}
local beats: { [Instance]: { [Player]: CombatRules.Beat } } = setmetatable({}, { __mode = "k" }) :: any -- o último golpe de cada um em cada policial, segurança e cachorro
local nets: { [Instance]: CombatRules.Net } = setmetatable({}, { __mode = "k" }) :: any -- a última rede em cada corpo (o do jogador e o do segurança)

---------------------------------------------------------------------
-- Utilidades
---------------------------------------------------------------------

local function serverNow(): number
	return Workspace:GetServerTimeNow()
end

local function num(inst: Instance, name: string, default: number): number
	local v = inst:GetAttribute(name)
	if type(v) == "number" and v == v then
		return v
	end
	return default
end

local function rootOf(character: Instance?): BasePart?
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

local function headOf(character: Instance?): BasePart?
	local head = character and character:FindFirstChild("Head")
	if head and head:IsA("BasePart") then
		return head
	end
	return rootOf(character)
end

local function dataOf(player: Player): any?
	local profile = Registry.Data and Registry.Data.Get(player)
	return if profile then profile.Data else nil
end

local function notify(player: Player, key: string, kind: string?)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, nil, kind)
	end
end

local function effect(name: string, at: any, extra: any?)
	if Registry.Remotes then
		Registry.Remotes.Effect:FireAllClients(name, at, extra)
	end
end

local function finite(v: Vector3): boolean
	return v.X == v.X and v.Y == v.Y and v.Z == v.Z and math.abs(v.X) < 1e7 and math.abs(v.Y) < 1e7 and math.abs(v.Z) < 1e7
end

-- a praça fica no centro do mapa (0, 0), com a vaga do Ferro-Velho encostada nela
local function inPlaza(root: BasePart): boolean
	return CombatRules.InPlaza(root.Position.X, root.Position.Z)
end

local function horizontal(v: Vector3): Vector3
	local flat = Vector3.new(v.X, 0, v.Z)
	return if flat.Magnitude > 1e-3 then flat.Unit else Vector3.zero
end

local function findTool(player: Player, id: string): Tool?
	for _, container in { player.Character, player:FindFirstChildOfClass("Backpack") } do
		local tool = container and container:FindFirstChild(id)
		if tool and tool:IsA("Tool") then
			return tool
		end
	end
	return nil
end

---------------------------------------------------------------------
-- A rede
---------------------------------------------------------------------

local function free(body: Instance, net: CombatRules.Net)
	if nets[body] == net and body:GetAttribute("Netted") ~= nil then
		body:SetAttribute("Netted", nil)
		local owner = Players:GetPlayerFromCharacter(body :: Model)
		if owner then
			Pace.Refresh(owner)
		end
	end
end

-- quem cuida deste corpo: o parado da casca de banana é dele
local function keeperOf(model: Model): any
	return if model:GetAttribute("HomeDog") ~= nil then Registry.HomeGuards
		elseif model:GetAttribute("Rival") ~= nil then Registry.Rivals
		elseif model:GetAttribute("IsPolice") == true then Registry.Police
		else Registry.Guards
end

-- a rede embrulha as pernas: a pessoa não anda (bate e pula no lugar), o segurança fica parado. Devolve se prendeu
local function tangle(body: Model, owner: Player?, def: any): boolean
	local net = CombatRules.Net(nets[body], def, serverNow())
	if not net or body:GetAttribute("Knocked") == true then
		return false
	end
	if not owner then
		local keeper = keeperOf(body)
		if not (keeper and keeper.Slip) then
			return false
		end
		local ok, held = pcall(keeper.Slip, body, def.Root)
		if not (ok and held == true) then
			return false
		end
	end
	nets[body] = net
	body:SetAttribute("Netted", net.Until)
	if owner then
		Pace.Refresh(owner)
	end
	task.delay(def.Root, free, body, net)
	return true
end

---------------------------------------------------------------------
-- Fôlego, dano e nocaute
---------------------------------------------------------------------

local function stand(character: Model)
	local root = rootOf(character)
	if root then
		root.Anchored = false
	end
	character:SetAttribute("Stamina", num(character, "MaxStamina", 100))
	character:SetAttribute("ProtectedUntil", serverNow() + Config.Combat.GetUpProtect)
	character:SetAttribute("Knocked", false)
end

local function getUp(player: Player, character: Model, serial: number)
	if knockSerial[player] ~= serial or not character.Parent or player.Character ~= character then
		return
	end
	if character:GetAttribute("Knocked") ~= true or character:GetAttribute("Jailed") == true then
		return -- na cadeia quem levanta a pessoa é o Game/Jail, pelo Combat.Rise
	end
	stand(character)
end

-- levanta agora quem está no chão, com o fôlego e a proteção de sempre (a saída da cadeia)
function Combat.Rise(player: Player)
	local character = player.Character
	if character and character.Parent and character:GetAttribute("Knocked") == true then
		stand(character)
	end
end

-- Pulando ou caindo na hora do nocaute: desce o personagem até o chão antes de ancorar (senão fica parado no ar
-- pelo KnockTime). Só desce: nunca sobe, e sem chão por perto fica onde está.
local function settleOnGround(character: Model, root: BasePart)
	-- da raiz até a sola do pé, pelas peças do corpo (vale para R15 e R6)
	local lowest = root.Position.Y - root.Size.Y / 2
	for _, part in character:GetChildren() do
		if part:IsA("BasePart") then
			local cf, size = part.CFrame, part.Size
			local half = (math.abs(cf.RightVector.Y) * size.X + math.abs(cf.UpVector.Y) * size.Y + math.abs(cf.LookVector.Y) * size.Z) / 2
			lowest = math.min(lowest, part.Position.Y - half)
		end
	end
	local standing = root.Position.Y - lowest
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local ignore: { Instance } = { character }
	local drops = Workspace:FindFirstChild("Drops")
	if drops then
		table.insert(ignore, drops)
	end
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true
	params.IgnoreWater = false -- na água, fica boiando na superfície
	local result = Workspace:Raycast(root.Position, Vector3.new(0, -Config.Combat.KnockGroundRay, 0), params)
	if not result then
		return
	end
	local drop = result.Distance - standing
	if drop > Config.Combat.KnockGroundSlack then
		character:PivotTo(character:GetPivot() - Vector3.new(0, drop, 0))
	end
end

-- Nocaute: fica tonto e parado por KnockTime, solta o malote e a arma
-- by = "police": o malote é recuperado pela polícia (Carry.Drop "police"); qualquer outro: cai no chão como sempre
function Combat.Knock(player: Player, by: string?)
	local character = player.Character
	local root = rootOf(character)
	if not (character and character.Parent and root) then
		return
	end
	if character:GetAttribute("Knocked") == true then
		return
	end
	character:SetAttribute("Stamina", 0)
	character:SetAttribute("LastHit", serverNow())
	character:SetAttribute("Knocked", true)
	if nets[character] then
		free(character, nets[character]) -- caiu: a rede se solta (e continua valendo o tempo sem ser preso)
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid:UnequipTools()
	end
	local okGround, errGround = pcall(settleOnGround, character, root)
	if not okGround then
		warn("[Combat] nocaute no chão falhou:", errGround)
	end
	root.AssemblyLinearVelocity = Vector3.zero
	root.Anchored = true
	effect("Dizzy", character, { seconds = Config.Combat.KnockTime })
	local lost = nil -- o que ele levava: a tela dele faz a foto da delegacia (MugShot), só enfeite
	if Registry.Carry then
		local bag = Registry.Carry.Get and Registry.Carry.Get(player)
		lost = if bag then LevelRules.Slip(bag) else nil
		Registry.Carry.Drop(player, if by == "police" then "police" else "knocked")
	end
	if player.Parent and Registry.Remotes then
		local jail = Registry.Jail ~= nil and Registry.Jail.IsJailed(player) -- foi para a cadeia: a tela dela é a do JailScene
		Registry.Remotes.Event:FireClient(player, "Knocked", { seconds = Config.Combat.KnockTime, by = by, bag = lost, jail = jail or nil })
	end
	if by == "house" and Registry.HomeGuards then -- foi o segurança da casa: daqui a pouco ele o joga na rua
		local ok, err = pcall(Registry.HomeGuards.OnKnock, player)
		if not ok then
			warn("[Combat] HomeGuards.OnKnock falhou:", err)
		end
	end
	local serial = (knockSerial[player] or 0) + 1
	knockSerial[player] = serial
	task.delay(Config.Combat.KnockTime, getUp, player, character, serial)
end

-- correndo com a capivara (Game/Race), na roda-gigante (Game/Wheel) ou na cadeia (Game/Jail): não leva golpe nem bate
local function racing(player: any): boolean
	return (Registry.Race ~= nil and Registry.Race.IsRacing(player)) or (Registry.Wheel ~= nil and Registry.Wheel.IsRiding(player))
		or (Registry.Jail ~= nil and Registry.Jail.IsJailed(player))
end

-- Tira fôlego de um jogador (attacker = nil: ambiente/segurança). Nocauteado ou protegido não toma dano.
function Combat.DamagePlayer(victim: Player, amount: number, attacker: Player?, by: string?): boolean
	if type(amount) ~= "number" or amount ~= amount or amount <= 0 then
		return false
	end
	if attacker == victim then
		return false
	end
	local character = victim.Character
	if not (character and character.Parent and rootOf(character)) then
		return false
	end
	local now = serverNow()
	if character:GetAttribute("Knocked") == true or now < num(character, "ProtectedUntil", 0) then
		return false
	end
	local escape = Registry.Escape
	if (escape and escape.IsHidden(victim)) or racing(victim) then
		return false -- escondido ou correndo com a capivara: ninguém o acerta
	end
	local stamina = math.max(0, num(character, "Stamina", 0) - amount)
	character:SetAttribute("Stamina", stamina)
	character:SetAttribute("LastHit", now)
	if stamina <= 0 then
		Combat.Knock(victim, by)
	end
	if escape then
		local ok, err = pcall(escape.OnHit, victim) -- o golpe derruba do skate
		if not ok then
			warn("[Combat] Escape.OnHit falhou:", err)
		end
	end
	return true
end

-- O Guards é dono do nocaute e do renascimento do segurança; aqui só baixa a vida e avisa.
function Combat.DamageGuard(model: Model, amount: number, attacker: Player?): boolean
	if type(amount) ~= "number" or amount ~= amount or amount <= 0 or not model.Parent then
		return false
	end
	local health = model:GetAttribute("Health")
	if type(health) ~= "number" or health <= 0 or model:GetAttribute("Knocked") == true then
		return false
	end
	local house = Registry.HomeGuards
	if house and attacker and house.Spares(model, attacker) then
		return false -- o dono e os amigos do bando não batem nos guardas da casa
	end
	if model:GetAttribute("HomeDog") ~= nil then -- o cachorro cuida da própria vida (Game/HomeGuards)
		return house ~= nil and house.Hurt(model, amount, attacker)
	elseif model:GetAttribute("Rival") ~= nil then -- o ladrão rival também (Game/Rivals)
		return Registry.Rivals ~= nil and Registry.Rivals.Hurt(model, amount, attacker)
	end
	model:SetAttribute("Health", math.max(0, health - amount))
	if attacker and Registry.Escape then
		Registry.Escape.Reveal(attacker) -- bater em policial ou segurança acaba com o sumiço
	end
	-- o policial (IsPolice, parte C) é dono do próprio nocaute e da própria perseguição: o golpe vai para a Police
	local isPolice = model:GetAttribute("IsPolice") == true
	local guards = if isPolice then Registry.Police else Registry.Guards
	if guards and type(guards.OnHit) == "function" then
		local ok, err = pcall(guards.OnHit, model, attacker)
		if not ok then
			warn(if isPolice then "[Combat] Police.OnHit falhou:" else "[Combat] Guards.OnHit falhou:", err)
		end
	end
	return true
end

local function damageGate(plotIndex: number, amount: number, attacker: Player)
	local invasion = Registry.Invasion
	if invasion and type(invasion.DamageGate) == "function" then
		local ok, err = pcall(invasion.DamageGate, plotIndex, amount, attacker)
		if not ok then
			warn("[Combat] Invasion.DamageGate falhou:", err)
		end
	end
end

---------------------------------------------------------------------
-- Alvos
---------------------------------------------------------------------

type Target = { kind: string, player: Player?, model: Model?, gatePart: BasePart?, plotIndex: number?, instance: Instance, point: Vector3 }

-- ponto da peça mais perto de `from` (para portões grandes)
local function closestPoint(part: BasePart, from: Vector3): Vector3
	local local3 = part.CFrame:PointToObjectSpace(from)
	local half = part.Size / 2
	local clamped = Vector3.new(math.clamp(local3.X, -half.X, half.X), math.clamp(local3.Y, -half.Y, half.Y), math.clamp(local3.Z, -half.Z, half.Z))
	return part.CFrame:PointToWorldSpace(clamped)
end

local function gatePartOf(plot: Model): BasePart?
	local built = plot:FindFirstChild("Built")
	local gate = built and built:FindFirstChild("Gate")
	-- portão aberto (vida zerada, atributo Open do Invasion) não segura golpe de ninguém
	if gate and gate:IsA("BasePart") and type(gate:GetAttribute("GatePlot")) == "number" and gate:GetAttribute("Open") ~= true then
		return gate
	end
	return nil
end

local function guardRoot(model: Model): BasePart?
	local root = model:FindFirstChild("HumanoidRootPart") or model.PrimaryPart
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

-- tudo que um golpe corpo a corpo pode acertar (menos o próprio atacante)
local function collectMelee(attacker: Player, from: Vector3): { Target }
	local list: { Target } = {}
	for _, other in Players:GetPlayers() do
		local character = other.Character
		local root = rootOf(character)
		if other ~= attacker and character and character.Parent and root then
			table.insert(list, { kind = "player", player = other, instance = character, point = root.Position })
		end
	end
	-- seguranças (Workspace.Guards), cachorros das casas (Workspace.HomeGuards), ladrões rivais (Workspace.Rivals) e policiais (Workspace.Police: só os
	-- de IsGuard, a pasta tem também postos e viaturas)
	for _, folderName in { "Guards", "Police", "HomeGuards", "Rivals" } do
		local guards = Workspace:FindFirstChild(folderName)
		for _, model in if guards then guards:GetChildren() else {} do
			local root = if model:IsA("Model") and model:GetAttribute("IsGuard") == true then guardRoot(model) else nil
			-- segurança caído (tonto ou sem vida) não segura o golpe de um alvo só
			local health = if model:IsA("Model") then model:GetAttribute("Health") else nil
			local down = model:GetAttribute("Knocked") == true or (type(health) == "number" and health <= 0)
			if root and not down then
				-- o rival foge de quem bate: vale a beira da caixa dele, e não o meio, senão a pancada de quem já o alcançou passava raspando
				local at = if folderName == "Rivals" then closestPoint(root, from) else root.Position
				table.insert(list, { kind = "guard", model = model :: Model, instance = model, point = at })
			end
		end
	end
	local plots = Registry.Plots
	local ownIndex = if plots then plots.IndexOf(attacker) else nil
	if plots then
		for index, plot in plots.Models() do
			local gate = if index ~= ownIndex then gatePartOf(plot) else nil -- ninguém quebra o próprio portão
			if gate then
				table.insert(list, { kind = "gate", gatePart = gate, plotIndex = index, instance = gate, point = closestPoint(gate, from) })
			end
		end
	end
	local truck = Registry.Armored and Registry.Armored.Hitbox()
	if truck then
		table.insert(list, { kind = "truck", instance = truck, point = closestPoint(truck, from) })
	end
	local robo = Registry.Robo and Registry.Robo.Hitbox()
	if robo then
		table.insert(list, { kind = "robo", instance = robo, point = closestPoint(robo, from) })
	end
	return list
end

-- Raycast único (golpe corpo a corpo e tiro): ignora o atacante e os malotes caídos, e atravessa peças
-- invisíveis ou sem colisão (zonas, gatilhos), menos a Hitbox que colide. Devolve o primeiro obstáculo de verdade, ou nil.
local PASS_MAX = 6

-- peça invisível ou sem colisão (zona, gatilho) não é obstáculo; portão, jogador e segurança sempre contam, e a Hitbox
-- que colide também (a colisão invisível dos modelos 3D do mapa: o carro e a casa cobrem quem se esconde atrás deles).
-- Acordo com o PlotBuilder: as caixas de colisão da cerca de madeira e do alambrado são invisíveis DE PROPÓSITO,
-- então golpe e tiro passam por elas (os vãos que se vê); o muro de tijolo é visível e segura, e o portão
-- (GatePlot) sempre segura. A regra é a CombatRules.SeeThrough (testada no combat_spec e no plotbuilder_spec); quem lê a peça é a Passes.
local function castSolid(attackerCharacter: Model, from: Vector3, vector: Vector3, through: { Instance }?): RaycastResult?
	local ignore: { Instance } = if through then table.clone(through) else {}
	table.insert(ignore, attackerCharacter)
	local drops = Workspace:FindFirstChild("Drops")
	if drops then
		table.insert(ignore, drops)
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.IgnoreWater = true
	local start = from
	local remaining = vector
	for _ = 1, PASS_MAX do
		params.FilterDescendantsInstances = ignore
		local result = Workspace:Raycast(start, remaining, params)
		if not result then
			return nil
		end
		local part = result.Instance
		if CombatRules.Passes(part) then
			table.insert(ignore, part)
		else
			return result
		end
	end
	params.FilterDescendantsInstances = ignore -- a última peça vista através também fica de fora do raio final
	return Workspace:Raycast(start, remaining, params)
end

-- a linha da cabeça do atacante até o alvo não pode bater em mais nada
local function lineOfSight(attackerCharacter: Model, from: Vector3, target: Target): boolean
	local result = castSolid(attackerCharacter, from, target.point - from)
	if not result then
		return true
	end
	return result.Instance == target.instance or result.Instance:IsDescendantOf(target.instance)
end

-- quem foi atingido pelo raycast (peça -> jogador, segurança ou portão)
local function resolveHit(instance: Instance, hitPoint: Vector3): Target?
	if instance:IsA("BasePart") then
		local gate = instance:GetAttribute("GatePlot")
		if type(gate) == "number" then
			return { kind = "gate", gatePart = instance, plotIndex = gate, instance = instance, point = hitPoint }
		elseif instance:GetAttribute("ArmoredTruck") == true then
			return { kind = "truck", instance = instance, point = hitPoint }
		elseif instance:GetAttribute("Robo") == true then
			return { kind = "robo", instance = instance, point = hitPoint }
		end
	end
	local model = instance:FindFirstAncestorOfClass("Model")
	while model and model ~= Workspace do
		local owner = Players:GetPlayerFromCharacter(model)
		if owner then
			return { kind = "player", player = owner, instance = model, point = hitPoint }
		end
		if model:GetAttribute("IsGuard") == true then
			return { kind = "guard", model = model, instance = model, point = hitPoint }
		end
		model = model:FindFirstAncestorOfClass("Model")
	end
	return nil
end

local function combatantOf(player: Player, character: Model, root: BasePart): any
	local bag = if Registry.Carry and Registry.Carry.Get then Registry.Carry.Get(player) else nil
	return {
		Id = player.UserId,
		Knocked = character:GetAttribute("Knocked") == true,
		ProtectedUntil = num(character, "ProtectedUntil", 0),
		InPlaza = inPlaza(root),
		Carrying = num(character, "Carrying", 0) > 0,
		Training = Registry.Treadmill ~= nil and Registry.Treadmill.Training(player),
		Chased = player:GetAttribute("Chased") == true,
		Learning = CombatRules.Learning(player:GetAttribute("Tutorial"), if bag then bag.Kind else nil),
	}
end

-- o golpe pode acertar este jogador? (nocauteado, protegido, do mesmo bando, a praça sem malote e quem corre, na esteira ou na corrida, não levam)
local function canHitPlayer(attacker: Player, attackerCharacter: Model, attackerRoot: BasePart, victim: Player): boolean
	local character = victim.Character
	local root = rootOf(character)
	if not (character and root) or racing(victim) then
		return false
	end
	if Registry.Gangs and Registry.Gangs.Same(attacker, victim) then
		return false -- do mesmo bando ninguém se bate
	end
	return CombatRules.CanHit(combatantOf(attacker, attackerCharacter, attackerRoot), combatantOf(victim, character, root), serverNow())
end

---------------------------------------------------------------------
-- Aplicar um golpe
---------------------------------------------------------------------

local function knockVelocity(def: any, from: Vector3, to: Vector3): Vector3
	local dir = horizontal(to - from)
	return dir * (def.Knockback * Config.Combat.KnockSpeedPerStud) + Vector3.new(0, def.Lift or Config.Combat.KnockLift, 0)
end

-- quanto falta para este golpe entrar neste policial, segurança ou cachorro (s): o ritmo dele é o da espera inteira (CombatRules.Land)
local function beat(attacker: Player, body: Instance, weaponId: string, star: number): number
	local mine = beats[body] or setmetatable({}, { __mode = "k" }) :: any
	beats[body] = mine
	local now = serverNow()
	local at = CombatRules.Land(mine[attacker], weaponId, star, now)
	mine[attacker] = { Weapon = weaponId, At = at }
	return at - now
end

-- devolve true se o golpe realmente acertou. from = de onde vem o empurrão (o estouro do maço); sem ele, de quem bateu. landed = já esperou a hora dele (beat)
local function applyHit(attacker: Player, attackerRoot: BasePart, weaponId: string, star: number, target: Target, from: Vector3?, landed: boolean?): boolean
	local def: any = Config.Weapons[weaponId]
	if target.kind == "guard" and target.model then
		local late = if landed then 0 else beat(attacker, target.model, weaponId, star)
		if late > 0 then
			task.delay(late, applyHit, attacker, attackerRoot, weaponId, star, target, from, true)
			return true
		elseif landed then
			local root = guardRoot(target.model)
			if not (attacker.Parent and root) then
				return false
			end
			target.point = root.Position -- ele andou nesse instante
		end
	end
	local source = from or attackerRoot.Position
	local netted = false
	local hit = false
	local good = false -- no DELEGADO ROBÔ: foi na portinha das costas, com o pé dele preso
	if target.kind == "player" and target.player then
		local victim = target.player
		local plot = Registry.Plots and Registry.Plots.Of(victim)
		local atHome = plot ~= nil and Registry.Plots.IsInside(victim, plot)
		local amount = CombatRules.Damage(weaponId, star, atHome, "player")
		hit = Combat.DamagePlayer(victim, amount, attacker)
		local character = victim.Character
		if hit and def.Knockback and character and character:GetAttribute("Knocked") ~= true and Registry.Remotes then
			-- o cliente da vítima é dono do corpo dela: ele aplica o empurrão
			Registry.Remotes.Event:FireClient(victim, "Knockback", { velocity = knockVelocity(def, source, target.point) })
		end
		if hit and def.Root and character then
			netted = tangle(character, victim, def)
		end
	elseif target.kind == "guard" and target.model then
		hit = Combat.DamageGuard(target.model, CombatRules.Damage(weaponId, star, false, "guard"), attacker)
		local root = guardRoot(target.model)
		if hit and def.Knockback and root then
			root.AssemblyLinearVelocity = knockVelocity(def, source, root.Position) -- segurança é do servidor
		end
		if hit and def.Root then
			netted = tangle(target.model, nil, def)
		end
	elseif target.kind == "gate" and target.plotIndex then
		damageGate(target.plotIndex, CombatRules.Damage(weaponId, star, false, "gate"), attacker)
		hit = true
	elseif target.kind == "truck" and Registry.Armored then
		local ok, counted = pcall(Registry.Armored.Hit, attacker, weaponId, CombatRules.Damage(weaponId, star, false, "truck"), Formulas.StarWait(star))
		if not ok then
			warn("[Combat] Armored.Hit falhou:", counted)
		end
		hit = ok and counted == true
	elseif target.kind == "robo" and Registry.Robo then
		local ok, counted, best = pcall(Registry.Robo.Hit, attacker, weaponId, CombatRules.Damage(weaponId, star, false, "truck"), Formulas.StarWait(star))
		if not ok then
			warn("[Combat] Robo.Hit falhou:", counted)
		end
		hit, good = ok and counted == true, best == true
	end
	if hit then
		-- by e on: quem e em quem, só para o desenho. No carro-forte bate muita gente ao mesmo tempo: By = só a tela de quem bateu treme
		effect("Hit_" .. (def.HitFx or weaponId), target.point, if target.kind == "truck"
			then { By = attacker.UserId, Truck = true, by = attacker.Character, on = target.instance }
			elseif target.kind == "robo" then { By = attacker.UserId, Robo = true, Good = good, by = attacker.Character, on = target.instance }
			else { by = attacker.Character, on = target.instance, net = if netted then def.Root else nil }) -- net: a rede pegou (as telas embrulham as pernas)
	end
	return hit
end

-- em volta do carro-forte (e do DELEGADO ROBÔ) cabe todo mundo: gente da turma na frente não segura a pancada (parede e segurança seguram)
local BIG = { truck = true, robo = true }
local function reachesTruck(attackerCharacter: Model, from: Vector3, target: Target): boolean
	local result = castSolid(attackerCharacter, from, target.point - from)
	local first = result and resolveHit(result.Instance, result.Position)
	return result == nil or (first ~= nil and (BIG[first.kind] or first.kind == "player"))
end

local function doMelee(player: Player, character: Model, root: BasePart, weaponId: string, star: number)
	local def = Config.Weapons[weaponId]
	local head = headOf(character) or root
	local from = head.Position
	local slack = Config.Combat.RangeSlack
	local look = root.CFrame.LookVector
	local all = def.Radius ~= nil -- Taco de Alumínio: acerta todo mundo em volta
	local reach = if all then def.Radius else def.Range

	local found: { Target } = {}
	for _, target in collectMelee(player, root.Position) do
		local inReach = if all or BIG[target.kind] -- (o carro-forte é grande: perto dele, qualquer lado serve)
			then (target.point - root.Position).Magnitude <= reach + slack
			else CombatRules.InCone(root.Position, look, target.point, reach + slack, Config.Combat.MeleeCone)
		if inReach then
			if target.kind ~= "player" or (target.player and canHitPlayer(player, character, root, target.player)) then
				local clear = if BIG[target.kind] then reachesTruck(character, from, target) else lineOfSight(character, from, target)
				if clear then
					table.insert(found, target)
				end
			end
		end
	end
	table.sort(found, function(a: Target, b: Target)
		return (a.point - root.Position).Magnitude < (b.point - root.Position).Magnitude
	end)
	for _, target in found do
		if BIG[target.kind] then
			applyHit(player, root, weaponId, star, target) -- no meio da turma, a pancada é dele: ninguém leva sem querer
			return
		end
	end
	for _, target in found do
		applyHit(player, root, weaponId, star, target)
		if not all then
			break -- só o alvo mais perto
		end
	end
end

local function muzzlePosition(player: Player, weaponId: string, fallback: Vector3): Vector3
	local tool = findTool(player, weaponId)
	local handle = tool and tool:FindFirstChild("Handle")
	local muzzle = handle and handle:FindFirstChild("Muzzle")
	if muzzle and muzzle:IsA("Attachment") then
		return muzzle.WorldPosition
	end
	return fallback
end

-- a espuma e o estouro passam por gente (quem está na frente não serve de escudo para quem está atrás); parede e portão seguram
local CROWD = 6
local function openWay(attackerCharacter: Model, from: Vector3, target: Target): boolean
	local through: { Instance } = {}
	for _ = 1, CROWD do
		local result = castSolid(attackerCharacter, from, target.point - from, through)
		if not result or result.Instance == target.instance or result.Instance:IsDescendantOf(target.instance) then
			return true
		end
		local first = resolveHit(result.Instance, result.Position)
		if not (first and (first.kind == "player" or first.kind == "guard")) then
			return false
		end
		table.insert(through, first.instance)
	end
	return false
end

-- um alvo que leva golpe deste jogador e está à vista daquele ponto
local function fair(player: Player, character: Model, root: BasePart, from: Vector3, target: Target): boolean
	if target.kind == "player" and not (target.player and canHitPlayer(player, character, root, target.player)) then
		return false
	end
	return if BIG[target.kind] then reachesTruck(character, from, target) else openWay(character, from, target)
end

-- bate em cada um da lista, do mais perto ao mais longe, até `most`. O carro-forte e o DELEGADO ROBÔ são grandes: com um deles na lista, a pancada é dele
local function strikeAll(player: Player, root: BasePart, weaponId: string, star: number, list: { Target }, center: Vector3, most: number, from: Vector3?)
	table.sort(list, function(a: Target, b: Target)
		return (a.point - center).Magnitude < (b.point - center).Magnitude
	end)
	for _, target in list do
		if BIG[target.kind] then
			applyHit(player, root, weaponId, star, target, from)
			return
		end
	end
	for i = 1, math.min(most, #list) do
		applyHit(player, root, weaponId, star, list[i], from)
	end
end

-- a Escopeta de Espuma: um leque na frente. first = quem o tiro do meio acertou
local function doFan(player: Player, character: Model, root: BasePart, weaponId: string, star: number, way: Vector3, first: Target?)
	local def: any = Config.Weapons[weaponId]
	local head = headOf(character) or root
	local list: { Target } = {}
	local slack = Config.Combat.RangeSlack
	for _, target in collectMelee(player, root.Position) do
		local direct = first ~= nil and first.instance == target.instance
		if (direct or CombatRules.InFan(root.Position, way, target.point, def.Range + slack, def.Spread)) and fair(player, character, root, head.Position, target) then
			table.insert(list, target)
		end
	end
	strikeAll(player, root, weaponId, star, list, root.Position, def.Most)
	local back = -horizontal(way) * def.Kick
	if Registry.Remotes then -- o coice: o corpo é da tela de quem atirou
		Registry.Remotes.Event:FireClient(player, "Knockback", { velocity = back + Vector3.new(0, 10, 0), kick = true })
	end
end

-- a Bazuca de Grana: o maço estoura no ponto em que bateu e pega quem está em volta (com parede no meio, não)
local function doBurst(player: Player, character: Model, root: BasePart, weaponId: string, star: number, at: Vector3, way: Vector3, first: Target?)
	local def: any = Config.Weapons[weaponId]
	local from = at - way * 0.6 + Vector3.new(0, 0.6, 0) -- um tico para fora da parede, senão ela tapa tudo
	local list: { Target } = {}
	for _, target in collectMelee(player, at) do
		local direct = first ~= nil and first.instance == target.instance
		if direct or ((target.point - at).Magnitude <= def.Radius and fair(player, character, root, from, target)) then
			table.insert(list, target)
		end
	end
	strikeAll(player, root, weaponId, star, list, at, #list, at)
end

local function doRanged(player: Player, character: Model, root: BasePart, weaponId: string, star: number, aim: Vector3)
	local def = Config.Weapons[weaponId]
	local head = headOf(character) or root
	local origin = head.Position
	local delta = aim - origin
	if delta.Magnitude < Config.Combat.MinAim then
		return
	end
	local direction = delta.Unit * def.Range -- sai da cabeça do servidor, no máximo até o alcance da arma
	local result = castSolid(character, origin, direction)
	-- alguém da turma no caminho, na praça, onde ninguém leva tiro: passa por ele e acerta o carro-forte
	local truck = result and Registry.Armored and Registry.Armored.Behind(origin, direction)
	if result and truck then
		local first = resolveHit(result.Instance, result.Position)
		if first and first.kind == "player" and first.player and not canHitPlayer(player, character, root, first.player) then
			result = truck
		end
	end
	-- na briga com o DELEGADO ROBÔ, a turma está do mesmo lado: o tiro passa por ela e acerta nele
	local robo = result and Registry.Robo and Registry.Robo.Behind(origin, direction)
	if result and robo then
		local first = resolveHit(result.Instance, result.Position)
		if first and first.kind == "player" then
			result = robo
		end
	end
	local endPoint = if result then result.Position else origin + direction

	local from = muzzlePosition(player, weaponId, origin)
	if weaponId == "Chinelo" then
		effect("Throw", from, { to = endPoint, weapon = weaponId, by = character }) -- o chinelo "volta para a mão": a ferramenta fica
	else
		effect("Tracer", from, { to = endPoint, weapon = weaponId, by = character })
	end

	local target = if result then resolveHit(result.Instance, result.Position) else nil
	local me = target ~= nil and (target.player == player or (target.kind == "gate" and target.plotIndex == (Registry.Plots and Registry.Plots.IndexOf(player)))) -- nem ele, nem o próprio portão
	if me or (target and target.kind == "player" and not (target.player and canHitPlayer(player, character, root, target.player))) then
		target = nil
	end
	if (def :: any).Spread then
		doFan(player, character, root, weaponId, star, direction.Unit, target)
	elseif def.Radius then
		doBurst(player, character, root, weaponId, star, endPoint, direction.Unit, target)
	elseif target then
		applyHit(player, root, weaponId, star, target)
	end
end

---------------------------------------------------------------------
-- Pedido de ataque (Remotes.Attack)
---------------------------------------------------------------------

local function magOf(player: Player): Mag
	local mag = mags[player]
	if not mag then
		mag = { ammo = Config.Weapons.Pistola.Magazine, reloadUntil = 0 }
		mags[player] = mag
	end
	return mag
end

local function setAmmoAttribute(player: Player, mag: Mag)
	local tool = findTool(player, "Pistola")
	if tool then
		tool:SetAttribute("Ammo", mag.ammo)
	end
end

-- gasta um tiro; vazio: recarrega sozinho e avisa uma vez
local function spendAmmo(player: Player, mag: Mag, star: number)
	mag.ammo -= 1
	setAmmoAttribute(player, mag)
	if mag.ammo <= 0 then
		local reload = Formulas.WeaponReload("Pistola", star)
		mag.reloadUntil = os.clock() + reload
		notify(player, "RELOADING", "info")
		task.delay(reload, function()
			if mags[player] == mag then
				mag.ammo = Config.Weapons.Pistola.Magazine
				setAmmoAttribute(player, mag)
			end
		end)
	end
end

local function onAttack(player: Player, weaponId: any, aimPoint: any)
	if not (Registry.RateLimit and Registry.RateLimit.Allow(player, "Attack", Config.Combat.AttackRate)) then
		return
	end
	if type(weaponId) ~= "string" then
		return
	end
	local def = Config.Weapons[weaponId]
	if not def or def.Enabled ~= true then
		return
	end
	local data = dataOf(player)
	if not data then
		return
	end
	-- só ataca com arma que tem (o Soco é de todos)
	local star = if type(data.Weapons) == "table" then data.Weapons[weaponId] else nil
	if weaponId == "Soco" then
		star = star or 1
	end
	if type(star) ~= "number" or star < 1 then
		return
	end

	local character = player.Character
	local root = rootOf(character)
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not (character and character.Parent and root and humanoid) then
		return
	end
	if character:GetAttribute("Knocked") == true or num(character, "Carrying", 0) > 0 then
		return
	end
	if Registry.Carry and Registry.Carry.IsCarrying(player) then
		return
	end
	if Registry.Escape and (Registry.Escape.IsHidden(player) or Registry.Escape.OnSkate(player)) then
		return -- escondido ou em cima do skate não se bate
	end
	if racing(player) then
		return -- na corrida não se bate em ninguém
	end
	if Registry.Robo and Registry.Robo.Held(player) then
		return -- acabou de levar um golpe do DELEGADO ROBÔ: está no chão ou de braços para cima
	end
	if Registry.Treadmill and Registry.Treadmill.Training(player) then
		return -- correndo na própria esteira não se bate (e ninguém bate nele: CombatRules.CanHit)
	end

	-- a ferramenta certa tem que estar na mão; o Soco só vale sem nenhuma ferramenta
	local equipped = character:FindFirstChildOfClass("Tool")
	if weaponId == "Soco" then
		if equipped then
			return
		end
	elseif not (equipped and equipped.Name == weaponId and equipped:GetAttribute("WeaponId") == weaponId) then
		return
	end

	local aim: Vector3? = nil
	if aimPoint ~= nil then
		if typeof(aimPoint) ~= "Vector3" or not finite(aimPoint) then
			return
		end
		aim = aimPoint
	end
	if def.Kind == "Ranged" then
		-- mira inválida (ausente ou em cima da cabeça) não gasta tiro nem o intervalo da arma
		local head = headOf(character) or root
		if not aim or (aim - head.Position).Magnitude < Config.Combat.MinAim then
			return
		end
	end

	-- carregador da Pistola
	local mag: Mag? = nil
	if def.Magazine then
		mag = magOf(player)
		if os.clock() < mag.reloadUntil then
			return
		end
	end

	-- intervalo da arma (com uma folga pequena para a rede)
	local now = os.clock()
	local times = lastAttack[player]
	if not times then
		times = {}
		lastAttack[player] = times
	end
	if not CombatRules.Ready(times, weaponId, now, Config.Combat.CooldownSlack, star) then
		return
	end
	times[weaponId] = now
	effect("Swing", character, { weapon = weaponId }) -- as outras telas mostram o golpe (um aviso por ataque aceito, acertando ou não)

	if def.Kind == "Melee" then
		doMelee(player, character, root, weaponId, star)
	else
		if mag then
			spendAmmo(player, mag, star)
		end
		doRanged(player, character, root, weaponId, star, aim :: Vector3)
	end
end

---------------------------------------------------------------------
-- Ferramentas na mochila
---------------------------------------------------------------------

local function buildTool(id: string, look: any?, star: number): Tool
	local def = Config.Weapons[id]
	local model = WeaponBuilder.Weapon(id, if look then look.Model else nil, star)
	local tool = Instance.new("Tool")
	tool.Name = id
	tool.RequiresHandle = true
	tool.CanBeDropped = false
	tool:SetAttribute("WeaponId", id) -- a tela traduz o nome/dica pelo WEAPON_<id>
	tool:SetAttribute("Kind", def.Kind)
	tool:SetAttribute("Star", star) -- o degrau: o minério que as telas mostram
	tool:SetAttribute("Look", if look then look.Id else nil) -- o visual raro (Game/RareArms); sem ele, a cara de sempre
	for _, child in model:GetChildren() do
		child.Parent = tool
	end
	model:Destroy()
	return tool
end

-- Deixa na mochila uma ferramenta para cada arma comprada (menos o Soco), sem repetir, e tira as que não são mais dele. A que trocou de visual é outra
-- ferramenta, e a que subiu de degrau também: se estava na mão, a nova volta para a mão. A luva do punho é só o Fist no personagem.
function Combat.GiveWeapons(player: Player)
	local data = dataOf(player)
	local backpack = player:FindFirstChildOfClass("Backpack")
	if not data or not backpack or type(data.Weapons) ~= "table" then
		return
	end
	local function owned(id: any): boolean
		local def = if type(id) == "string" then Config.Weapons[id] else nil
		return def ~= nil and def.Enabled == true and id ~= "Soco" and type(data.Weapons[id]) == "number"
	end
	local function lookOf(id: string): any?
		return if Registry.RareArms then Registry.RareArms.Worn(player, id) else nil
	end
	local function starOf(id: string): number
		return math.max(1, math.floor(data.Weapons[id]))
	end
	if player.Character then
		player.Character:SetAttribute("Fist", if type(data.Weapons.Soco) == "number" then starOf("Soco") else 1)
	end
	local have: { [string]: boolean } = {}
	local held: string? = nil
	for _, container in { backpack, player.Character } do
		if container then
			for _, child in container:GetChildren() do
				if child:IsA("Tool") and child:GetAttribute("WeaponId") ~= nil then
					local id = child:GetAttribute("WeaponId")
					local look = lookOf(id)
					if owned(id) and not have[id] and child:GetAttribute("Look") == (if look then look.Id else nil) and child:GetAttribute("Star") == starOf(id) then
						have[id] = true
					else
						if container == player.Character then
							held = id
						end
						child:Destroy()
					end
				end
			end
		end
	end
	for id in Config.Weapons do
		if owned(id) and not have[id] then
			local tool = buildTool(id, lookOf(id), starOf(id))
			if id == "Pistola" then
				tool:SetAttribute("Ammo", magOf(player).ammo)
			end
			tool.Parent = backpack
			local humanoid = if held == id and player.Character then player.Character:FindFirstChildOfClass("Humanoid") else nil
			if humanoid then
				humanoid:EquipTool(tool)
			end
		end
	end
end

---------------------------------------------------------------------
-- Início
---------------------------------------------------------------------

function Combat.OnPlayerRemoving(player: Player)
	lastAttack[player] = nil
	mags[player] = nil
	knockSerial[player] = nil
end

local function giveWeapons(player: Player)
	local ok, err = pcall(Combat.GiveWeapons, player)
	if not ok then
		warn("[Combat] GiveWeapons falhou:", err)
	end
end

local function hook(player: Player)
	local function onCharacter()
		task.spawn(function()
			if player:WaitForChild("Backpack", 10) then
				giveWeapons(player)
			end
		end)
	end
	player.CharacterAdded:Connect(onCharacter)
	-- o Roblox troca a mochila a cada personagem e ela pode chegar depois do CharacterAdded (a de antes some com
	-- as ferramentas): a nova sempre recebe as armas (GiveWeapons não repete ferramenta)
	player.ChildAdded:Connect(function(child)
		if child:IsA("Backpack") then
			task.defer(giveWeapons, player)
		end
	end)
	if player.Character then
		onCharacter()
	end
end

function Combat.Init()
	Registry.Remotes.Attack.OnServerEvent:Connect(onAttack)

	Players.PlayerAdded:Connect(hook)
	for _, player in Players:GetPlayers() do
		hook(player)
	end

	-- o fôlego volta sozinho depois de RegenDelay sem levar dano
	task.spawn(function()
		while true do
			local dt = math.min(task.wait(Config.Combat.RegenTick), 1)
			local ok, err = pcall(function()
				local now = serverNow()
				for _, player in Players:GetPlayers() do
					local character = player.Character
					if character and character.Parent and character:GetAttribute("Knocked") ~= true then
						local legs = if character:GetAttribute("Netted") ~= nil then character:FindFirstChildOfClass("Humanoid") else nil
						if legs and legs.WalkSpeed > 0 then
							Pace.Refresh(player) -- soltou o malote no meio da rede: as pernas continuam presas
						end
						local maxStamina = num(character, "MaxStamina", 0)
						local stamina = num(character, "Stamina", 0)
						if stamina < maxStamina and now - num(character, "LastHit", -math.huge) >= Config.Combat.RegenDelay then
							character:SetAttribute("Stamina", math.min(maxStamina, stamina + Config.Combat.Regen * dt))
						end
					end
				end
			end)
			if not ok then
				warn("[Combat] fôlego falhou:", err)
			end
		end
	end)
end

return Combat
