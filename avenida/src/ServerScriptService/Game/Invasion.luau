--[[
	Invasion: portão, porta, decodificadores e roubo do cofre (GDD 5.2 e 6).
	- Um estado por terreno com dono: as regras puras (InvasionRules), o portão e o alarme. O estado vale
	  para um dono só: terreno com dono novo começa do zero.
	- Portão: o Combat chama DamageGate. Vida zerada abre por Config.Gate.OpenFor e volta com a vida cheia;
	  depois de RegenIdle sem golpe recupera RegenPercent da vida por segundo. Alarme ao dono no máximo a cada AlarmEvery.
	- Porta: prompt "Invader" de HoldDoor s. Escolhe o decodificador (PickDecoder), gasta e roda Start. Um laço de
	  Config.Invasion.Tick chama Cancel (longe, nocauteado, saiu) e Tick (abriu, fechou, zerou).
	  Segurança 0: a porta fica sempre destrancada. Começar a segurar o cofre abre uma abertura "pendente" curta
	  (StealHold + UnlockedGrace: cofre trancado, alarme no máximo a cada AlarmEvery); só um roubo a estende para OpenFor
	  (e a proteção vem quando fechar). Soltar antes da hora sem roubo fecha na hora, sem proteção.
	- Cofre: prompt "Invader" de StealHold s com a porta aberta: TrySteal -> Carry.Give (malote de invasão).
	- Andares de cima (Shared/FloorRules, Game/Floors): o monte de cada um segue as regras do cofre (Invasion.AttachFloor põe o botão): a mesma porta, o mesmo segurar conferido,
	  um malote só por ladrão em cada abertura (do cofre OU de um andar) e no máximo PerRaid andares por abertura. Quem entra atrás deles também toca o alarme, e a faixa do
	  dono diz em que andar o ladrão está.
	- Escudo de novato: Data.PlayTimeNow < NewbieShield protege a base do dono (ShieldUntil no save e na placa).
	- Proteção pós-roubo: espelhada no save (ProtectedUntil) e na placa; nela o portão não toma dano e a porta não aceita decodificador.
	- Dono sai com invasão em andamento: OwnerLeft divide 40% do cofre entre quem está no terreno, antes do save final.
	- O Plots.Rebuild recria o Built: ApplyVisuals põe de novo os prompts e o estado do portão, da porta e dos pistões.
	Nada aqui espera (yield) entre conferir e mudar o estado: dois pedidos no mesmo instante não se atropelam.
	Efeitos (Remotes.Effect): "Decoder" (porta, { seconds, by } para começar; { stop = true, by? } para parar) e
	"Pistons" (porta ou portão abrindo).
	A porta e as travas em 3D (os modelos Porta e Trava<Id>) quem anima é a tela de cada um (DoorFX), pelos atributos do Built: LocksOut (quantas
	travas já soltaram), LocksBusy (tem decodificador trabalhando) e DoorOpen. A colisão é a peça Door, aqui.
	Com a casa por dentro (Config.Home.On, Game/Home) a porta da rua nunca abre girando nem perde a colisão: "aberta" quer dizer que os de fora
	podem entrar (o atributo DoorFree do Built, e o INVADIR no lugar do decodificador), e o cofre fica no salão. O resto é igual.
	- Estão roubando a casa (Config.HomeAlarm): alguém de fora lá dentro, com o que roubar e podendo. As telas leem o terreno: Robber (o UserId de quem está
	  lá dentro; nil = ninguém) e Horn (quantas buzinas já tocaram: mudou, toca). O dono recebe também o Remotes.Alarm com { Id, Horn }.
	A casa de um vizinho que está fora do jogo (Game/Neighbors) segue as mesmas regras: o dono é uma tabela no lugar do Player (Plots.HolderOf). Muda só
	que ninguém tira nada dele: o dinheiro do malote é do jogo, uma vez por dia em cada vizinho.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local FloorBook = require(ReplicatedStorage.Shared.FloorBook)
local FloorRules = require(ReplicatedStorage.Shared.FloorRules)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local HomeAlarmRules = require(ReplicatedStorage.Shared.HomeAlarmRules)
local InvasionRules = require(ReplicatedStorage.Shared.InvasionRules)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
local Registry = require(script.Parent.Registry)

local Invasion = {}

type Gate = { HP: number, MaxHP: number, OpenUntil: number, LastHitAt: number, LastAlarmAt: number }
type State = {
	owner: Player,
	rules: any, -- InvasionRules.new()
	gate: Gate,
	workers: { [number]: Player }, -- UserId -> invasor com decodificador trabalhando
	decoderIds: { [number]: string }, -- UserId -> qual decodificador está trabalhando (devolvido se a porta abrir antes)
	raiders: { [number]: Player }, -- quem encaixou decodificador nesta invasão (recebe "a porta abriu")
	used: { [number]: { [string]: number } }, -- UserId -> quantos de cada ele gastou nesta invasão (na casa de um vizinho eles voltam: giveDecoders)
	alarm: boolean,
	alarmUntil: number, -- o alarme do portão fica ligado até aqui (o da porta e do cofre segue a invasão)
	pending: boolean, -- abertura de casa sem segurança aberta por quem começou a segurar o cofre, ainda sem roubo
	vaultHolders: { [number]: boolean }, -- UserId de quem está segurando o cofre nessa abertura pendente
	vaultAlarmAt: number, -- último alarme dado por segurar o cofre (no máximo um a cada AlarmEvery)
	doorShown: boolean?, -- último estado aplicado na porta (nil = aplicar de novo)
	shieldUntil: number, -- último ShieldUntil escrito (-1 = escrever de novo)
	shieldWarned: boolean,
	siren: any, -- HomeAlarmRules.new(): quem está roubando a casa agora e as buzinas do último minuto
	upstairs: number?, -- em que andar de cima estava o ladrão da faixa, na última vez que o dono soube
}

local Inv = Config.Invasion
local CLOCK_JITTER = 2 -- o tempo de jogo anda em segundos inteiros: diferença menor que isto não reescreve o ShieldUntil

-- motivo do InvasionRules.CanStart -> aviso para o invasor
local REASON_KEY = {
	SHIELD = "BASE_SHIELD",
	PROTECTED = "BASE_PROTECTED",
	OPEN = "DOOR_OPEN",
	NO_SECURITY = "NO_SECURITY",
}

local states: { [number]: State } = {}
local gone: { [Player]: boolean } = {} -- dono saindo (entre o OnPlayerRemoving e o Release o terreno ainda é dele)
local holds: { [Player]: { [string]: number } } = {} -- [jogador]["Door3"] = os.clock() do começo do segurar
local lastNotice: { [Player]: { [string]: number } } = {}

---------------------------------------------------------------------
-- Utilidades
---------------------------------------------------------------------

local function serverNow(): number
	return Workspace:GetServerTimeNow()
end

local function dataOf(player: Player): any?
	if NeighborRules.Away(player) then
		return (player :: any).Data -- os níveis da casa de quem está fora do jogo: não é o save dele, e nunca é gravado
	end
	local profile = Registry.Data and Registry.Data.Get(player)
	return if profile then profile.Data else nil
end

local function rootOf(player: Player?): BasePart?
	local character = player and player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

local function isKnocked(player: Player): boolean
	return player.Character ~= nil and player.Character:GetAttribute("Knocked") == true
end

-- correndo com a capivara (Game/Race): não invade nada
local function racing(player: any): boolean
	return Registry.Race ~= nil and Registry.Race.IsRacing(player)
end

local function isCarrying(player: Player): boolean
	local carry = Registry.Carry
	return carry ~= nil and carry.IsCarrying(player)
end

local function plotModel(index: number): Model?
	local plots = Registry.Plots
	return if plots then plots.Models()[index] else nil
end

local function builtChild(index: number, name: string): Instance?
	local plot = plotModel(index)
	local built = plot and plot:FindFirstChild("Built")
	return built and built:FindFirstChild(name)
end

local function builtPart(index: number, name: string): BasePart?
	local part = builtChild(index, name)
	return if part and part:IsA("BasePart") then part else nil
end

local function securityOf(data: any): number
	local house = Config.House[data.House] or Config.House[1]
	return Formulas.Security(data.Pistons or {}, house.Slots)
end

local function notify(player: Player, key: string, args: { [string]: any }?, kind: string?)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, args, kind)
	end
end

-- o mesmo aviso para o mesmo jogador no máximo a cada NotifyEvery (golpes no portão se repetem muito)
local function notifyLimited(player: Player, key: string, args: { [string]: any }?, kind: string?)
	local list = lastNotice[player]
	if not list then
		list = {}
		lastNotice[player] = list
	end
	local now = os.clock()
	if list[key] and now - list[key] < Inv.NotifyEvery then
		return
	end
	list[key] = now
	notify(player, key, args, kind)
end

local function effect(name: string, at: Instance | Vector3, extra: { [string]: any }?)
	if Registry.Remotes then
		Registry.Remotes.Effect:FireAllClients(name, at, extra)
	end
end

local function push(player: Player)
	if player.Parent and Registry.Economy then
		Registry.Economy.Push(player)
	end
end

local function hook(system: string, fn: string, ...: any): any
	local mod = Registry[system]
	if mod and type(mod[fn]) == "function" then
		local ok, result = pcall(mod[fn], ...)
		if ok then
			return result
		end
		warn("[Invasion] " .. system .. "." .. fn .. " falhou:", result)
	end
	return nil
end

-- segurar o prompt: o servidor confere o tempo (pedido sem segurar de verdade não vale)
local function holdBegan(player: Player, key: string)
	local list = holds[player]
	if not list then
		list = {}
		holds[player] = list
	end
	list[key] = os.clock()
end

local function holdEnded(player: Player, key: string, hold: number)
	local list = holds[player]
	local t = list and list[key]
	if t and os.clock() - t < hold * Inv.HoldTolerance then
		list[key] = nil -- soltou antes da hora
	end
end

local function holdDone(player: Player, key: string, hold: number): boolean
	if hold <= 0 then
		return true
	end
	local list = holds[player]
	local t = list and list[key]
	if not t then
		return false
	end
	list[key] = nil
	local elapsed = os.clock() - t
	return elapsed >= hold * Inv.HoldTolerance and elapsed <= hold + Inv.HoldMargin
end

---------------------------------------------------------------------
-- Estado por terreno
---------------------------------------------------------------------

local function stateOf(index: number): State?
	local plot = plotModel(index)
	local owner = plot and Registry.Plots.HolderOf(plot)
	if not owner or gone[owner] then
		states[index] = nil -- dono saindo: ninguém começa nada enquanto o save final corre
		return nil
	end
	local st = states[index]
	if st and st.owner == owner then
		return st
	end
	local rules = InvasionRules.new()
	local data = dataOf(owner)
	rules.ProtectedUntil = if data then tonumber(data.ProtectedUntil) or 0 else 0 -- voltou dentro dos 3 min: continua protegido
	local fresh: State = {
		owner = owner,
		rules = rules,
		gate = { HP = 0, MaxHP = 0, OpenUntil = 0, LastHitAt = 0, LastAlarmAt = 0 },
		workers = {},
		decoderIds = {},
		raiders = {},
		used = {},
		alarm = false,
		alarmUntil = 0,
		pending = false,
		vaultHolders = {},
		vaultAlarmAt = 0,
		doorShown = nil,
		shieldUntil = -1,
		shieldWarned = false,
		siren = HomeAlarmRules.new(),
	}
	states[index] = fresh
	return fresh
end

local function shieldOn(): boolean
	return Inv.StudioShield or not RunService:IsStudio()
end

-- Segundos que faltam do escudo de novato (10 min de jogo somados); 0 = sem escudo
function Invasion.ShieldLeft(player: Player): number
	local data = Registry.Data
	if not data or not data.Get(player) or not shieldOn() then
		return 0
	end
	return math.max(0, Inv.NewbieShield - data.PlayTimeNow(player))
end

-- é a casa de alguém do bando dela? (Game/Gangs)
local function friend(player: Player, st: State): boolean
	if NeighborRules.Away(st.owner) then
		return Registry.Neighbors.Friend(player, st.owner)
	end
	return Registry.Gangs ~= nil and Registry.Gangs.Same(player, st.owner)
end

-- a casa de um vizinho que está fora do jogo: cada pessoa, uma vez por dia em cada um, e só alguns por dia. Na de quem está aqui, sempre nil
local function tired(player: Player, st: State): string?
	return if NeighborRules.Away(st.owner) then Registry.Neighbors.Refuse(player, st.owner) else nil
end

-- nil = pode invadir; senão a chave do aviso
local function blockedBy(st: State, now: number, player: Player): string?
	if friend(player, st) then
		return "GANG_FRIEND"
	end
	local limit = if st.rules.StoleThisOpening[player.UserId] then nil else tired(player, st) -- levou o malote e a porta ainda está aberta: a invasão de hoje é esta
	if limit then
		return limit
	end
	if Invasion.ShieldLeft(st.owner) > 0 then
		return "BASE_SHIELD"
	end
	if now < st.rules.ProtectedUntil then
		return "BASE_PROTECTED"
	end
	return nil
end

-- escreve o ShieldUntil (save e placa) e avisa o dono 1 vez quando falta 1 minuto
local function refreshShield(index: number, st: State, data: any)
	local left = Invasion.ShieldLeft(st.owner)
	local untilAt = if left > 0 then math.floor(serverNow() + left) else 0
	if math.abs(untilAt - st.shieldUntil) >= CLOCK_JITTER or (untilAt == 0) ~= (st.shieldUntil == 0) then
		local ended = untilAt == 0 and st.shieldUntil > 0
		st.shieldUntil = untilAt
		data.ShieldUntil = untilAt
		local plot = plotModel(index)
		if plot then
			plot:SetAttribute("ShieldUntil", untilAt)
		end
		if ended then
			push(st.owner)
		end
	end
	if not st.shieldWarned and left > 0 and Registry.Data.PlayTimeNow(st.owner) >= Inv.NewbieWarnAt then
		st.shieldWarned = true
		notify(st.owner, "SHIELD_ENDING", nil, "info")
	end
end

---------------------------------------------------------------------
-- Alarme do dono
---------------------------------------------------------------------

local function invasionActive(st: State, now: number): boolean
	local r = st.rules
	return next(r.Working) ~= nil or r.Removed > 0 or r.Open or now < st.gate.OpenUntil
end

-- liga o alarme (atributo do terreno + Remotes.Alarm ao dono); key = aviso extra ao dono (nil = sem aviso)
local function raiseAlarm(index: number, st: State, invader: Player, key: string?)
	st.alarm = true
	local plot = plotModel(index)
	if plot then
		plot:SetAttribute("Alarm", true)
	end
	local owner = st.owner
	if owner.Parent and Registry.Remotes then
		Registry.Remotes.Alarm:FireClient(owner, true, invader.DisplayName, index)
		if key then
			notify(owner, key, { name = invader.DisplayName }, "bad")
		end
	end
end

local function updateAlarm(index: number, st: State, now: number)
	if not st.alarm or invasionActive(st, now) or now < st.alarmUntil then
		return
	end
	st.alarm = false
	local plot = plotModel(index)
	if plot then
		plot:SetAttribute("Alarm", false)
	end
	if st.owner.Parent and Registry.Remotes then
		Registry.Remotes.Alarm:FireClient(st.owner, false)
	end
end

-- em que andar de cima ele está (nil = no salão)
local function floorOf(player: Player?): number?
	local home = Registry.Home
	return if player and home and home.FloorOf then home.FloorOf(player) else nil
end

-- estão roubando a casa: who = quem está lá dentro (nil = saiu); horn = a buzina toca agora. O alarme fica ligado enquanto a pessoa estiver lá e After s
-- depois da buzina (o updateAlarm desliga)
local function robbing(index: number, st: State, who: Player?, horn: boolean, now: number)
	local plot = plotModel(index)
	if plot then
		plot:SetAttribute("Robber", if who then who.UserId else nil)
		if horn then
			plot:SetAttribute("Horn", (tonumber(plot:GetAttribute("Horn")) or 0) + 1)
		end
	end
	if not who then
		return
	end
	st.alarm = true
	st.alarmUntil = math.max(st.alarmUntil, now + (if horn then Config.HomeAlarm.After else 2 * Inv.Tick))
	if plot then
		plot:SetAttribute("Alarm", true)
	end
	st.upstairs = floorOf(who)
	if st.owner.Parent and Registry.Remotes then
		Registry.Remotes.Alarm:FireClient(st.owner, true, who.DisplayName, index, { Id = who.UserId, Horn = horn, Floor = st.upstairs })
	end
end

-- a cada volta do laço: quem é de fora e está lá dentro (Game/Home), e se veio roubar: há o que levar, a casa não está protegida, não é da quadrilha do
-- dono, não está de mala na mão nem já levou a desta abertura
local function stepSiren(index: number, st: State, data: any, now: number)
	local home = Registry.Home
	local inside, people = {}, {}
	local rich: boolean? = nil -- há o que levar, no cofre ou num andar? (só se pergunta com gente de fora lá dentro)
	for _, player in if home then home.PlayerList() else {} do
		if player ~= st.owner and home.InsideOf(player) == index then
			people[player.UserId] = player
			if rich == nil then
				rich = Formulas.StealAmount(data.Vault) > 0 or (Registry.Floors ~= nil and Registry.Floors.Any(st.owner))
			end
			inside[player.UserId] = rich == true and not isCarrying(player) and not st.rules.StoleThisOpening[player.UserId] and blockedBy(st, now, player) == nil
		end
	end
	local before = st.siren.Who
	local rang = HomeAlarmRules.Step(st.siren, inside, now)
	local who = st.siren.Who
	if rang or who ~= before or (who and floorOf(people[who]) ~= st.upstairs) then
		robbing(index, st, if who then people[who] else nil, rang ~= nil, now)
	elseif who then
		st.alarmUntil = math.max(st.alarmUntil, now + 2 * Inv.Tick)
	end
end

-- alguém está invadindo esta casa agora? (o ladrão rival espera a vez: Game/Rivals)
function Invasion.Busy(index: number): boolean
	local st = states[index]
	return st ~= nil and (st.alarm or st.pending or invasionActive(st, serverNow()))
end

-- o alarme da casa quando é um ladrão rival na porta; key = o nome dele no Strings (a tela da dona traduz)
function Invasion.RivalAlarm(owner: Player, key: string, on: boolean)
	local index = Registry.Plots.IndexOf(owner)
	local plot = index and plotModel(index)
	if not index or not plot or (not on and Invasion.Busy(index)) then
		return -- um ladrão de verdade ligou o dele no meio: é o outro que desliga
	end
	plot:SetAttribute("Alarm", on)
	if owner.Parent and Registry.Remotes then
		if on then
			Registry.Remotes.Alarm:FireClient(owner, true, key, index)
		else
			Registry.Remotes.Alarm:FireClient(owner, false)
		end
	end
end

---------------------------------------------------------------------
-- Visual: portão, porta e pistões
---------------------------------------------------------------------

-- posição "fechada" de uma peça ou modelo, guardada na primeira vez (o Built novo sempre nasce fechado)
local function closedPivot(inst: Instance): CFrame?
	local saved = inst:GetAttribute("ClosedPivot")
	if typeof(saved) == "CFrame" then
		return saved
	end
	local cf = if inst:IsA("BasePart") then inst.CFrame elseif inst:IsA("Model") then inst:GetPivot() else nil
	if cf then
		inst:SetAttribute("ClosedPivot", cf)
	end
	return cf
end

local function moveTo(inst: Instance, cf: CFrame)
	if inst:IsA("BasePart") then
		TweenService:Create(inst, TweenInfo.new(Inv.MoveTween, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { CFrame = cf }):Play()
	elseif inst:IsA("Model") then
		inst:PivotTo(cf)
	end
end

local function setLook(built: Instance, name: string, value: any)
	if built:GetAttribute(name) ~= value then
		built:SetAttribute(name, value)
	end
end

-- as travas que a tela mostra soltas: uma a uma, enquanto o decodificador trabalha (os pontos de cada vaga estão nas peças Piston<k>)
local function showLocks(index: number, st: State, now: number)
	local plot = plotModel(index)
	local built = plot and plot:FindFirstChild("Built")
	if not built then
		return
	end
	local points = {}
	while built:FindFirstChild("Piston" .. #points + 1) do
		local def = Config.Pistons[(built:FindFirstChild("Piston" .. #points + 1) :: Instance):GetAttribute("PistonId") :: any]
		table.insert(points, if def then def.Points else 0)
	end
	local progress = InvasionRules.Progress(st.rules, now)
	setLook(built, "LocksOut", if st.rules.Open then #points elseif progress <= 0 then 0 else InvasionRules.LocksOut(points, progress + Inv.LocksLead))
	setLook(built, "LocksBusy", not st.rules.Open and next(st.rules.Working) ~= nil)
end

-- aberta: a porta gira para dentro (sem colisão) e os pistões em blocos recolhem; fechada: tudo volta
local function showDoor(index: number, open: boolean)
	local plot = plotModel(index)
	local built = plot and plot:FindFirstChild("Built")
	local door = built and built:FindFirstChild("Door")
	if not (built and door and door:IsA("BasePart")) then
		return
	end
	local closed = closedPivot(door) :: CFrame
	local half = door.Size.X / 2
	local swung = closed * CFrame.new(-half, 0, 0) * CFrame.Angles(0, math.rad(Inv.DoorSwing), 0) * CFrame.new(half, 0, 0)
	local home = Config.Home.On -- a casa por dentro (Game/Home): a porta fica fechada e sólida
	door.CanCollide = home or not open
	moveTo(door, if open and not home then swung else closed)
	if home then
		setLook(built, "DoorFree", open)
	else
		setLook(built, "DoorOpen", open)
	end
	for _, child in built:GetChildren() do
		local base = if child:IsA("BasePart") and string.match(child.Name, "^Piston%d+$") then closedPivot(child) else nil
		if base then
			moveTo(child, if open then base * CFrame.new(0, -(child :: BasePart).Size.Y * Inv.PistonSink, 0) else base)
		end
	end
end

local function houseLook(data: any): any
	local level = math.floor(tonumber(data.House) or 1)
	local best = 1
	for n in Config.PlotLook.House do
		if n <= level and n > best then
			best = n
		end
	end
	return Config.PlotLook.House[best]
end

-- a porta fechou: quem não é dono e ficou dentro da casa sai pela frente (a porta nunca prende ninguém)
local function ejectIntruders(index: number, st: State)
	local door = builtPart(index, "Door")
	local data = dataOf(st.owner)
	local closed = door and closedPivot(door)
	if not (door and data and closed) then
		return
	end
	local look = houseLook(data)
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if player ~= st.owner and root and player.Character then
			local rel = closed:PointToObjectSpace(root.Position) -- a frente da porta é +Z; a casa fica em -Z
			if rel.Z < 0 and rel.Z > -(look.D + 1) and math.abs(rel.X) < look.W / 2 and math.abs(rel.Y) < look.H then
				player.Character:PivotTo(closed * CFrame.new(0, 0, Inv.EjectOut) * CFrame.Angles(0, math.pi, 0))
			end
		end
	end
end

local attachDoorPrompt: (index: number) -> () -- os prompts ficam no fim do arquivo

-- porta aberta = invasão abriu (ou casa sem segurança: destrancada para invasores). force: peças novas (Rebuild)
local function refreshDoor(index: number, st: State, security: number, force: boolean?)
	local want = st.rules.Open or security == 0
	if st.doorShown == want and not force then
		return
	end
	local wasOpen = st.doorShown
	st.doorShown = want
	showDoor(index, want)
	if Config.Home.On then
		-- destrancada, quem é de fora tem o INVADIR (Game/Home) no lugar do decodificador; trancou, quem ficou lá dentro sai pela frente
		local door = builtPart(index, "Door")
		local decoder = door and door:FindFirstChild("DecoderPrompt")
		if want and decoder then
			decoder:Destroy()
		elseif not want and door and not decoder then
			attachDoorPrompt(index)
		end
		hook("Home", "OnDoor", index, want)
	elseif wasOpen == true and not want then
		ejectIntruders(index, st)
	end
end

-- a passagem é a colisão da peça Gate; as folhas escancarando, a torta e o cadeado voando são da tela de cada um (GateFX, pelo atributo Open)
local function showGate(index: number, open: boolean)
	local gate = builtPart(index, "Gate")
	if not gate then
		return
	end
	gate.CanCollide = not open
	gate.CanQuery = not open -- tiro passa pelo vão aberto (CanQuery só desliga com CanCollide desligado)
	local sky = gate:FindFirstChild("Sky") -- a parede invisível em cima dele (PlotBuilder)
	if sky and sky:IsA("BasePart") then
		sky.CanCollide = not open
		sky.CanQuery = not open
	end
	gate:SetAttribute("Open", open)
end

local function showGateHP(index: number, g: Gate)
	local gate = builtPart(index, "Gate")
	if not gate then
		return
	end
	local hp = math.ceil(g.HP)
	if gate:GetAttribute("HP") ~= hp then
		gate:SetAttribute("HP", hp)
	end
	if gate:GetAttribute("MaxHP") ~= g.MaxHP then
		gate:SetAttribute("MaxHP", g.MaxHP)
	end
end

-- vida máxima do portão pelo nível do cercado; cercado novo = portão novo (vida cheia, fechado). false = sem portão
local function syncGate(st: State): boolean
	local data = dataOf(st.owner)
	local row = data and Config.Fence[data.Fence]
	local max = if row and row.Enabled then row.Gate else 0
	local g = st.gate
	if max ~= g.MaxHP then
		g.MaxHP = max
		g.HP = max
		g.OpenUntil = 0
	end
	return max > 0
end

---------------------------------------------------------------------
-- Portão (chamado pelo Combat)
---------------------------------------------------------------------

function Invasion.DamageGate(plotIndex: number, amount: number, attacker: Player)
	if type(plotIndex) ~= "number" or type(amount) ~= "number" or amount ~= amount or amount <= 0 or amount == math.huge then
		return
	end
	if typeof(attacker) ~= "Instance" or not attacker:IsA("Player") then
		return
	end
	local st = stateOf(plotIndex)
	local gate = builtPart(plotIndex, "Gate")
	if not st or not gate or attacker == st.owner or not syncGate(st) then
		return
	end
	local now = serverNow()
	local g = st.gate
	if now < g.OpenUntil then
		return -- já está aberto
	end
	local why = blockedBy(st, now, attacker)
	if why then
		notifyLimited(attacker, why, nil, "bad")
		return
	end
	g.HP = math.max(0, g.HP - amount)
	g.LastHitAt = now
	if Registry.HomeGuards then
		local ok, err = pcall(Registry.HomeGuards.OnGate, plotIndex) -- o cachorro corre latir no portão
		if not ok then
			warn("[Invasion] HomeGuards.OnGate falhou:", err)
		end
	end
	-- o alarme fica ligado enquanto apanha; o aviso ao dono sai no máximo a cada AlarmEvery
	st.alarmUntil = math.max(st.alarmUntil, now + Config.Gate.AlarmFor)
	if now - g.LastAlarmAt >= Config.Gate.AlarmEvery then
		g.LastAlarmAt = now
		raiseAlarm(plotIndex, st, attacker, "GATE_ALARM")
	end
	if g.HP <= 0 then
		g.OpenUntil = now + Config.Gate.OpenFor
		showGate(plotIndex, true)
		effect("Pistons", gate)
	end
	showGateHP(plotIndex, g)
end

local function stepGate(index: number, st: State, now: number, dt: number)
	if not syncGate(st) then
		return
	end
	local g = st.gate
	if g.OpenUntil > 0 and now >= g.OpenUntil then
		g.OpenUntil = 0
		g.HP = g.MaxHP -- volta com a vida cheia
		showGate(index, false)
	elseif now >= g.OpenUntil and g.HP < g.MaxHP and now - g.LastHitAt >= Config.Gate.RegenIdle then
		g.HP = math.min(g.MaxHP, g.HP + g.MaxHP * Config.Gate.RegenPercent * dt)
	end
	showGateHP(index, g)
end

---------------------------------------------------------------------
-- Porta: decodificadores
---------------------------------------------------------------------

-- centro da porta fechada (a porta aberta gira; a distância conta sempre do vão)
local function doorPoint(index: number): Vector3?
	local door = builtPart(index, "Door")
	local cf = door and closedPivot(door)
	return if cf then cf.Position else nil
end

-- primeira invasão tentada (analytics), contada no save
local function countTry(player: Player, data: any)
	local stats = data.Stats
	if type(stats) ~= "table" then
		return
	end
	stats.InvasionTries = (tonumber(stats.InvasionTries) or 0) + 1
	if stats.InvasionTries == 1 then
		local minutes = math.floor(Registry.Data.PlayTimeNow(player) / 60 / Config.Analytics.MinutesStep + 0.5) * Config.Analytics.MinutesStep
		hook("Analytics", "LogFirst", player, "FirstInvasionLogged", Config.Analytics.FirstInvasion, minutes)
	end
end

local function countUsed(st: State, uid: number, id: string, n: number)
	local mine = st.used[uid] or {}
	mine[id] = (mine[id] or 0) + n
	st.used[uid] = mine
end

-- a casa de um vizinho que está fora do jogo paga o de uma lojinha, menos do que um decodificador custa: os que ele gastou nesta porta voltam para ele
local function giveDecoders(st: State, player: Player)
	local data, mine = dataOf(player), st.used[player.UserId]
	st.used[player.UserId] = nil
	local total = 0
	for id, n in if data and mine then mine else {} do
		data.Decoders[id] = (tonumber(data.Decoders[id]) or 0) + n
		total += n
	end
	if total > 0 then
		notify(player, "NEIGHBOR_DECODERS", nil, "good")
		push(player)
	end
end

local function onDoorTriggered(index: number, player: Player)
	if not Registry.RateLimit.Allow(player, "Decoder", Inv.RateLimit) then
		return
	end
	local held = holdDone(player, "Door" .. index, Inv.HoldDoor)
	local st = stateOf(index)
	if not st or player == st.owner or not held then
		return
	end
	local data, ownerData = dataOf(player), dataOf(st.owner)
	local door, point, root = builtPart(index, "Door"), doorPoint(index), rootOf(player)
	if not (data and ownerData and door and point and root) or isKnocked(player) or racing(player) then
		return
	end
	if isCarrying(player) then
		notifyLimited(player, "ALREADY_CARRYING", nil, "bad")
		return
	end
	if (root.Position - point).Magnitude > Inv.StayRadius then
		return
	end
	if friend(player, st) then
		notifyLimited(player, "GANG_FRIEND", nil, "bad")
		return
	end
	local limit = tired(player, st)
	if limit then
		notifyLimited(player, limit, nil, "bad") -- antes de gastar o decodificador
		return
	end
	local now = serverNow()
	local r = st.rules
	local security = securityOf(ownerData)
	local ok, reason = InvasionRules.CanStart(r, security, now, false, Invasion.ShieldLeft(st.owner) > 0)
	if not ok then
		notifyLimited(player, REASON_KEY[reason :: string] or "BASE_PROTECTED", nil, "bad")
		return
	end
	if r.Working[player.UserId] then
		notifyLimited(player, "DECODER_BUSY", nil, "bad")
		return
	end
	local id = InvasionRules.PickDecoder(data.Decoders or {}, security - r.Removed)
	if not id then
		notifyLimited(player, "NO_DECODER", nil, "bad")
		return
	end
	local points = Config.Decoders[id].Points
	local fresh = next(r.Working) == nil and r.Removed == 0 -- primeiro decodificador desta invasão
	if not InvasionRules.Start(r, player.UserId, points, now) then
		return
	end
	data.Decoders[id] -= 1 -- gasto na hora (GDD 6.2)
	st.decoderIds[player.UserId] = id
	countUsed(st, player.UserId, id, 1)
	if not st.raiders[player.UserId] then
		countTry(player, data)
	end
	st.workers[player.UserId] = player
	st.raiders[player.UserId] = player
	if fresh then
		raiseAlarm(index, st, player, "INVADING")
	end
	local seconds = points * Inv.SecondsPerPoint
	effect("Decoder", door, { seconds = seconds, by = player.UserId })
	notify(player, "DECODER_STARTED", { seconds = seconds }, "info")
	push(player)
end

-- decodificador perdido: longe da porta, nocauteado, sem personagem ou fora do jogo
local function cancelStrays(index: number, st: State)
	local point = doorPoint(index)
	local lost = {}
	for uid in st.rules.Working do
		local invader = st.workers[uid]
		local root = if invader and invader.Parent then rootOf(invader) else nil
		local far = point ~= nil and root ~= nil and (root.Position - point).Magnitude > Inv.StayRadius
		if not invader or not root or far or isKnocked(invader) then
			table.insert(lost, uid)
		end
	end
	local door = builtPart(index, "Door")
	for _, uid in lost do
		InvasionRules.Cancel(st.rules, uid)
		local invader = st.workers[uid]
		st.workers[uid] = nil
		if invader then
			notify(invader, "DECODER_LOST", nil, "bad")
		end
		if door then
			effect("Decoder", door, { stop = true, by = uid })
		end
	end
end

-- a porta abriu com os pontos de outros: quem ainda tinha decodificador trabalhando não tirou nada com ele, então ele
-- volta para o inventário (perder fica só para quem se afasta ou é nocauteado, GDD 6.2)
local function refundWorking(st: State)
	for uid in st.rules.Working do
		local invader, id = st.workers[uid], st.decoderIds[uid]
		local data = if invader and invader.Parent then dataOf(invader) else nil
		if data and id and type(data.Decoders) == "table" then
			data.Decoders[id] = (tonumber(data.Decoders[id]) or 0) + 1
			countUsed(st, uid, id, -1)
			notify(invader, "DECODER_REFUND", nil, "good")
			push(invader)
		end
	end
end

local function stopDecoders(index: number, st: State)
	for uid in st.rules.Working do
		InvasionRules.Cancel(st.rules, uid)
	end
	table.clear(st.workers)
	table.clear(st.decoderIds)
	local door = builtPart(index, "Door")
	if door then
		effect("Decoder", door, { stop = true })
	end
end

local function stepPlot(index: number, now: number, dt: number)
	local st = stateOf(index)
	local data = st and dataOf(st.owner)
	if not st or not data then
		return
	end
	local r = st.rules
	local security = securityOf(data)
	refreshShield(index, st, data)
	cancelStrays(index, st)

	local before = {}
	for uid in r.Working do
		before[uid] = true
	end
	local result = InvasionRules.Tick(r, security, now)
	for uid in before do
		if not r.Working[uid] then -- terminou
			local invader = st.workers[uid]
			st.workers[uid] = nil
			if invader and result ~= "closed" then
				notify(invader, "DECODER_DONE", { done = math.min(r.Removed, security), total = security }, "good")
			end
		end
	end

	if result == "opened" then
		refundWorking(st)
		stopDecoders(index, st) -- os que ainda trabalhavam não servem mais: a porta já abriu
		local door = builtPart(index, "Door")
		if door and door.Parent and not door.Parent:FindFirstChild("Porta") then -- com os modelos, o vapor e o som são do DoorFX
			effect("Pistons", door)
		end
		for _, raider in st.raiders do
			notify(raider, "DOOR_OPENED", nil, "good")
		end
		notify(st.owner, "DOOR_BROKEN", nil, "bad")
	elseif result == "closed" then
		stopDecoders(index, st)
		table.clear(st.raiders)
		table.clear(st.used)
		st.pending = false
		table.clear(st.vaultHolders)
		if r.ProtectedUntil > now then -- alguém levou malote: proteção pós-roubo no save e na placa
			data.ProtectedUntil = r.ProtectedUntil
			notify(st.owner, "PROTECTED_NOW", { minutes = math.ceil(Inv.ProtectAfterSteal / 60) }, "good")
		end
		if Registry.Plots then
			Registry.Plots.SetSignAttributes(st.owner)
		end
		push(st.owner)
	elseif result == "reset" and next(r.Working) == nil then
		-- 45 s sem terminar decodificador: o progresso zerou (um decodificador recém-encaixado continua valendo)
		stopDecoders(index, st)
		table.clear(st.raiders)
		table.clear(st.used)
	end

	refreshDoor(index, st, security)
	showLocks(index, st, now)
	stepGate(index, st, now, dt)
	stepSiren(index, st, data, now)
	updateAlarm(index, st, now)
end

---------------------------------------------------------------------
-- Cofre: o malote de invasão
---------------------------------------------------------------------

-- confere quem está no cofre (ou no monte de um andar: at); devolve (estado, save do dono, segurança) ou nil
local function vaultCheck(index: number, player: Player, at: BasePart?): (State?, any, number)
	local st = stateOf(index)
	if not st or player == st.owner then
		return nil, nil, 0
	end
	local plot, vault, root = plotModel(index), at or builtPart(index, "Vault"), rootOf(player)
	local ownerData = dataOf(st.owner)
	if not (plot and vault and root and ownerData and dataOf(player)) or isKnocked(player) or racing(player) then
		return nil, nil, 0
	end
	if isCarrying(player) then
		notifyLimited(player, "ALREADY_CARRYING", nil, "bad")
		return nil, nil, 0
	end
	if not Registry.Plots.IsInside(player, plot) or (root.Position - vault.Position).Magnitude > Inv.PromptDistance + Inv.DistanceSlack then
		return nil, nil, 0
	end
	local why = blockedBy(st, serverNow(), player)
	if why then
		notifyLimited(player, why, nil, "bad")
		return nil, nil, 0
	end
	return st, ownerData, securityOf(ownerData)
end

-- casa sem segurança: a porta já está destrancada. Segurar o cofre abre uma abertura PENDENTE curta (o dono não
-- esvazia o cofre durante os 3 s); só um roubo a estende para OpenFor. O alarme por segurar sai no máximo a cada AlarmEvery.
-- worth = há o que levar; hold = quanto se segura (o cofre, se não disser)
local function openUnlocked(index: number, st: State, player: Player, worth: boolean, security: number, now: number, hold: number?)
	local r = st.rules
	if security ~= 0 or not worth then
		return
	end
	local untilAt = now + (hold or Inv.StealHold) + Inv.UnlockedGrace
	if r.Open then
		if st.pending then
			r.OpenUntil = math.max(r.OpenUntil, untilAt) -- outro invasor começou a segurar depois
		end
		return
	end
	r.Open = true
	r.OpenUntil = untilAt
	r.Removed = 0
	r.StoleThisOpening = {}
	st.pending = true
	if st.siren.Who == nil and now - st.vaultAlarmAt >= Config.Gate.AlarmEvery then -- com a buzina da entrada, o dono já sabe
		st.vaultAlarmAt = now
		raiseAlarm(index, st, player, "INVADING")
	end
end

-- a abertura pendente terminou sem roubo (soltou antes, falhou ou o dono saiu): fecha na hora, sem proteção,
-- e o alarme desliga se nada mais (decodificador, portão aberto, golpe recente) o segura. force: ignora quem ainda segura
local function closePending(index: number, st: State, now: number, force: boolean?)
	if not st.pending or (not force and next(st.vaultHolders) ~= nil) then
		return
	end
	local r = st.rules
	st.pending = false
	table.clear(st.vaultHolders)
	r.Open = false
	r.OpenUntil = 0
	r.Removed = 0
	r.StoleThisOpening = {}
	updateAlarm(index, st, now)
end

-- o que se segura: o cofre desta base ou, com `floor`, o monte daquele andar
local function keyOf(index: number, floor: number?): string
	return if floor then "Floor" .. index .. "_" .. floor else "Vault" .. index
end

-- (at e floor: o monte de um andar; o cofre não manda nenhum dos dois)
local function onVaultBegan(index: number, player: Player, at: BasePart?, floor: number?)
	holdBegan(player, keyOf(index, floor))
	if not Registry.RateLimit.Allow(player, "StealBegin", Inv.RateLimit) then
		return
	end
	local st, ownerData, security = vaultCheck(index, player, at)
	if not st then
		return
	end
	if security == 0 then
		local worth = if floor then Registry.Floors.Full(st.owner, floor) > 0 else Formulas.StealAmount(ownerData.Vault) > 0
		openUnlocked(index, st, player, worth, security, serverNow(), if floor then FloorRules.Hold(floor) else nil) -- já tranca o cofre: o dono não esvazia antes
		if st.pending then
			st.vaultHolders[player.UserId] = true
		end
	elseif not st.rules.Open then
		notifyLimited(player, "DOOR_LOCKED", nil, "bad")
		return
	end
	-- Crown (frente coroa): a coroa está neste telhado e ainda não pode ir com esta pessoa? Ela sabe antes de gastar a vez (o vizinho só abre uma por dia)
	local word = hook("Crown", "Stuck", player, index)
	if word then
		notifyLimited(player, word.Key, word.Args, "info")
	end
end

-- o nível da base de alguém, e quanto o dinheiro tirado do cofre dele vale para quem leva (LevelRules.Bag: os mesmos minutos, da máquina do ladrão)
local function levelOf(owner: any): number
	return LevelRules.Level(dataOf(owner))
end

-- o que a base do dono rende por segundo, com os tesouros e os passes (quem está fora do jogo não tem conta: vale a máquina)
local function flowOf(owner: any): number?
	return if Registry.Economy and Registry.Economy.Flow and not NeighborRules.Away(owner) then Registry.Economy.Flow(owner) else nil
end

local function worth(player: Player, amount: number, owner: any, flow: number?): number
	return LevelRules.Bag({ Kind = "invasion", Amount = amount, Neighbor = NeighborRules.Away(owner), Level = levelOf(owner), Flow = flow or flowOf(owner) }, levelOf(player))
end

-- dá o malote; se der erro no meio, vale o que ficou (malote nas costas = dinheiro entregue)
local function giveBag(player: Player, amount: number, owner: Player, index: number): boolean
	local carry = Registry.Carry
	if not carry then
		return false
	end
	-- Revenge: o dono está marcado por ter roubado este jogador? O extra viaja no registro, à parte, e só vale na entrega
	-- Crown (frente coroa): é a base da coroa? A marca vai no registro, e quem entregar o saco em casa leva a coroa
	-- Neighbor: a casa era de um vizinho que está fora do jogo. O dinheiro é do jogo, e nunca "volta" para ele (CarryRules)
	local ok, given = pcall(carry.Give, player, {
		Kind = "invasion", Amount = amount, VictimId = owner.UserId, Neighbor = if NeighborRules.Away(owner) then true else nil, Level = levelOf(owner), Flow = flowOf(owner),
		Revenge = hook("Revenge", "Extra", player, owner, worth(player, amount, owner)), Crown = hook("Crown", "Mark", player, index),
	})
	if ok then
		return given == true
	end
	warn("[Invasion] Carry.Give falhou:", given)
	return carry.IsCarrying(player)
end

-- devolve true se o malote saiu
local function tryVaultSteal(index: number, player: Player): boolean
	if not Registry.RateLimit.Allow(player, "Steal", Inv.RateLimit) then
		return false
	end
	if not holdDone(player, "Vault" .. index, Inv.StealHold) then
		return false
	end
	local st, ownerData, security = vaultCheck(index, player)
	if not st then
		return false
	end
	local now = serverNow()
	local r = st.rules
	if Formulas.StealAmount(ownerData.Vault) <= 0 then
		notifyLimited(player, "VAULT_EMPTY", nil, "bad")
		return false
	end
	openUnlocked(index, st, player, true, security, now)
	if not r.Open or now >= r.OpenUntil then
		notifyLimited(player, "DOOR_LOCKED", nil, "bad")
		return false
	end
	if r.StoleThisOpening[player.UserId] then
		notifyLimited(player, "ALREADY_STOLE", nil, "bad")
		return false
	end
	local amount = math.min(InvasionRules.TrySteal(r, player.UserId, ownerData.Vault, now), ownerData.Vault)
	local away = NeighborRules.Away(st.owner)
	if away and amount > 0 then
		amount = Registry.Neighbors.Loot(player) -- quem está fora do jogo não perde nada: é o jogo que paga
	end
	if amount <= 0 then
		return false
	end
	local out = if away then 0 else amount
	ownerData.Vault -= out -- sai do cofre na hora (GDD 6.2)
	if not giveBag(player, amount, st.owner, index) then
		ownerData.Vault += out -- devolve exatamente o que saiu
		r.StoleThisOpening[player.UserId] = nil
		return false
	end
	if st.pending then
		st.pending = false
		r.OpenUntil = now + Inv.OpenFor -- o roubo vale como abertura inteira: fecha com proteção
	end
	robbing(index, st, player, HomeAlarmRules.Grab(st.siren, player.UserId, now), now) -- a buzina de novo; o aviso escrito ao dono é o VAULT_ROBBED logo abaixo
	local shown = math.floor(amount)
	notify(st.owner, "VAULT_ROBBED", { name = player.DisplayName, amount = shown }, "bad")
	notify(player, "YOU_STOLE", { amount = math.floor(worth(player, amount, st.owner)) }, "good") -- o que vale para quem leva
	if Registry.Remotes then -- só para as cenas (StarterPlayerScripts/VaultCam): a câmera de segurança do dono e a luz do cofre no rosto de quem abriu
		if not away then
			Registry.Remotes.Event:FireClient(st.owner, "VaultRobbed", { thief = player.UserId, plot = index })
		end
		Registry.Remotes.Event:FireClient(player, "VaultOpened", { plot = index })
	end
	hook("Revenge", "Stolen", player, st.owner, amount) -- depois da câmera de segurança: o cartaz de PROCURADO na tela do dono
	if away then
		Registry.Neighbors.Stolen(player, st.owner, amount) -- a conta do dia, e o recado para quando ele voltar
		giveDecoders(st, player)
	end
	if Registry.Plots then
		Registry.Plots.SetSignAttributes(st.owner)
	end
	push(st.owner)
	push(player)
	hook("Tutorial", "OnEvent", player, "Stole", { amount = shown })
	return true
end

-- o monte de um andar de cima: as mesmas travas do cofre, e o malote na cor do minério. Devolve true se saiu
local function tryFloorSteal(index: number, player: Player, at: BasePart, floor: number): boolean
	if not Registry.RateLimit.Allow(player, "Steal", Inv.RateLimit) or not holdDone(player, keyOf(index, floor), FloorRules.Hold(floor)) then
		return false
	end
	local st, _, security = vaultCheck(index, player, at)
	if not st or floorOf(player) ~= floor then
		return false
	end
	local now, r, owner, floors = serverNow(), st.rules, st.owner, Registry.Floors
	if floors.Full(owner, floor) <= 0 then
		notifyLimited(player, "FLOOR_EMPTY", nil, "bad")
		return false
	end
	openUnlocked(index, st, player, true, security, now)
	local may, why = InvasionRules.TryFloor(r, player.UserId, floor, FloorBook.PerRaid, now)
	if not may then
		notifyLimited(player, why :: string, nil, "bad")
		return false
	end
	local m, lost = floors.Take(owner, player, floor) -- sai do monte na hora, como o dinheiro sai do cofre
	local given = false
	if m then
		m.VictimId, m.Level = owner.UserId, levelOf(owner)
		m.Revenge = hook("Revenge", "Extra", player, owner, LevelRules.Bag(m, levelOf(player)))
		m.Crown = hook("Crown", "Mark", player, index)
		local ok, got = pcall(Registry.Carry.Give, player, m)
		if not ok then
			warn("[Invasion] Carry.Give falhou:", got)
		end
		given = if ok then got == true else isCarrying(player)
		if not given then
			floors.Back(m, owner, m.Amount, true) -- volta exatamente o que saiu, sem aviso
		end
	end
	if not given then
		r.StoleThisOpening[player.UserId] = nil
		return false
	end
	if st.pending then
		st.pending = false
		r.OpenUntil = now + Inv.OpenFor -- o roubo vale como abertura inteira: fecha com proteção
	end
	robbing(index, st, player, HomeAlarmRules.Grab(st.siren, player.UserId, now), now)
	local ore = FloorRules.Ore(floor).Id
	notify(owner, "FLOOR_ROBBED", { name = player.DisplayName, ore = ore }, "bad")
	notify(player, "YOU_STOLE", { amount = LevelRules.Bag(m, levelOf(player)) }, "good")
	hook("Revenge", "Stolen", player, owner, lost) -- na conta do dono: o que ele deixou de recolher
	hook("Analytics", "Log", player, FloorBook.EventStolen, LevelRules.Bag(m, levelOf(player)), { minerio = ore })
	push(owner)
	push(player)
	hook("Tutorial", "OnEvent", player, "Stole", { amount = LevelRules.Bag(m, levelOf(player)) })
	return true
end

local function onVaultTriggered(index: number, player: Player, at: BasePart?, floor: number?)
	local st = states[index]
	if st then
		st.vaultHolders[player.UserId] = nil -- terminou de segurar
	end
	if not (if at and floor then tryFloorSteal(index, player, at, floor) else tryVaultSteal(index, player)) then
		st = states[index]
		if st then
			closePending(index, st, serverNow()) -- sem roubo: a abertura pendente não fica trancando o cofre
		end
	end
end

-- soltou o cofre antes da hora: sai da abertura pendente (e ela fecha se ninguém mais segura)
local function onVaultEnded(index: number, player: Player, floor: number?)
	local key, hold = keyOf(index, floor), if floor then FloorRules.Hold(floor) else Inv.StealHold
	local list = holds[player]
	local began = list and list[key]
	holdEnded(player, key, hold)
	local st = states[index]
	if not st or not st.vaultHolders[player.UserId] then
		return
	end
	if began and os.clock() - began >= hold * Inv.HoldTolerance then
		return -- segurou até o fim: o Triggered decide (ou a abertura curta vence sozinha no laço)
	end
	st.vaultHolders[player.UserId] = nil
	closePending(index, st, serverNow())
end

---------------------------------------------------------------------
-- Prompts (o Built é recriado a cada Rebuild: põe de novo)
---------------------------------------------------------------------

local function makePrompt(parent: BasePart, name: string, index: number, actionKey: string, objectKey: string, actionText: string, objectText: string, hold: number): ProximityPrompt
	local old = parent:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = name
	prompt.ActionText = actionText
	prompt.ObjectText = objectText
	prompt.HoldDuration = hold
	prompt.MaxActivationDistance = Inv.PromptDistance
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("For", "Invader")
	prompt:SetAttribute("PlotIndex", index)
	prompt:SetAttribute("ActionKey", actionKey)
	prompt:SetAttribute("ObjectKey", objectKey)
	prompt.Parent = parent
	return prompt
end

function attachDoorPrompt(index: number)
	local door = builtPart(index, "Door")
	if door then
		local key = "Door" .. index
		local prompt = makePrompt(door, "DecoderPrompt", index, "PROMPT_DECODER", "PROMPT_DOOR", "Encaixar decodificador", "Porta", Inv.HoldDoor)
		prompt.PromptButtonHoldBegan:Connect(function(player: Player)
			holdBegan(player, key)
		end)
		prompt.PromptButtonHoldEnded:Connect(function(player: Player)
			holdEnded(player, key, Inv.HoldDoor)
		end)
		prompt.Triggered:Connect(function(player: Player)
			onDoorTriggered(index, player)
		end)
	end
end

-- o botão de levar o monte de um andar (o Game/Floors chama com a peça dele, quando a sala nasce)
function Invasion.AttachFloor(index: number, floor: number, at: BasePart)
	local prompt = makePrompt(at, "StealPrompt", index, "FLOOR_STEAL", "ORE_" .. FloorRules.Ore(floor).Id, "Roubar", "Tesouro", FloorRules.Hold(floor))
	prompt.MaxActivationDistance = FloorBook.Prompt
	prompt.PromptButtonHoldBegan:Connect(function(player: Player)
		onVaultBegan(index, player, at, floor)
	end)
	prompt.PromptButtonHoldEnded:Connect(function(player: Player)
		onVaultEnded(index, player, floor)
	end)
	prompt.Triggered:Connect(function(player: Player)
		onVaultTriggered(index, player, at, floor)
	end)
end

local function attachPrompts(index: number)
	attachDoorPrompt(index)
	local vault = builtPart(index, "Vault")
	if vault then
		local prompt = makePrompt(vault, "StealPrompt", index, "PROMPT_STEAL", "PROMPT_VAULT", "Roubar", "Cofre", Inv.StealHold)
		prompt.PromptButtonHoldBegan:Connect(function(player: Player)
			onVaultBegan(index, player)
		end)
		prompt.PromptButtonHoldEnded:Connect(function(player: Player)
			onVaultEnded(index, player)
		end)
		prompt.Triggered:Connect(function(player: Player)
			onVaultTriggered(index, player)
		end)
	end
	hook("Tap", "OnPlot", index) -- frente coroa: o botão PUXAR UM GATO na máquina de dinheiro
end

-- Chamado pelo Plots.Rebuild depois de recriar o Built: prompts e estado visual de novo, sem duplicar nada
function Invasion.ApplyVisuals(plotIndex: number)
	local st = stateOf(plotIndex)
	local data = st and dataOf(st.owner)
	if not st or not data then
		return
	end
	local now = serverNow()
	attachPrompts(plotIndex)
	if syncGate(st) then
		showGate(plotIndex, now < st.gate.OpenUntil)
		showGateHP(plotIndex, st.gate)
	end
	refreshDoor(plotIndex, st, securityOf(data), true) -- peças novas: aplica de novo (fechou agora? expulsa quem ficou dentro)
	showLocks(plotIndex, st, now)
	local door = builtPart(plotIndex, "Door")
	if door then
		for uid, w in st.rules.Working do -- o efeito dos decodificadores passa para a porta nova
			local left = w.StartedAt + w.Points * Inv.SecondsPerPoint - now
			if left > 0 then
				effect("Decoder", door, { seconds = left, by = uid })
			end
		end
	end
	st.shieldUntil = -1
	refreshShield(plotIndex, st, data)
end

---------------------------------------------------------------------
-- Consultas e saída
---------------------------------------------------------------------

-- >>> COROA E GATO (frente coroa): o gato da máquina (Game/Tap) usa as mesmas travas do cofre
-- quem segurou o botão da máquina em `at` está dentro da casa, com a porta aberta (ou sem trava nenhuma) e sem nada que a proteja? Com o malote nas
-- costas também vale: ele não carrega nada. (false, a chave do aviso)
function Invasion.CanTap(index: number, player: Player, at: Vector3): (boolean, string?)
	local st, plot, root = stateOf(index), plotModel(index), rootOf(player)
	local ownerData = if st then dataOf(st.owner) else nil
	if not (st and plot and root and ownerData and dataOf(player)) or player == st.owner or isKnocked(player) or racing(player) then
		return false, nil
	end
	if not Registry.Plots.IsInside(player, plot) or (root.Position - at).Magnitude > Config.Tap.Near + Inv.DistanceSlack then
		return false, nil
	end
	local now = serverNow()
	local why = blockedBy(st, now, player)
	if why then
		return false, why
	end
	if securityOf(ownerData) > 0 and not (st.rules.Open and now < st.rules.OpenUntil) then
		return false, "DOOR_LOCKED"
	end
	return true, nil
end
-- <<< COROA E GATO
-- O Plots chama antes de tirar a casa de um vizinho que está fora do jogo: quem estava no meio de uma invasão recebe de volta o que gastou na porta
function Invasion.OnVacate(index: number)
	local st = states[index]
	if st then
		for _, raider in st.raiders do
			giveDecoders(st, raider)
		end
		stopDecoders(index, st)
		states[index] = nil
	end
end

-- O cofre está trancado pelo alarme? (decodificador trabalhando ou porta aberta; o Economy.Collect pergunta)
function Invasion.VaultLocked(owner: Player): boolean
	local index = Registry.Plots and Registry.Plots.IndexOf(owner)
	local st = if index then states[index] else nil
	if not st or st.owner ~= owner then
		return false
	end
	return InvasionRules.VaultLocked(st.rules, serverNow())
end

-- o dono saiu com invasão em andamento: 40% do cofre vai direto para a carteira de quem está no terreno
local function ownerFled(index: number, st: State, owner: Player, now: number)
	local data, plot, economy = dataOf(owner), plotModel(index), Registry.Economy
	if not (data and plot and economy) then
		return
	end
	closePending(index, st, now, true) -- alguém só segurando o cofre (sem roubo) não é invasão em andamento
	local ids, byId = {}, {}
	for _, other in Registry.Plots.PlayersInside(plot, true) do -- só quem passou do cercado (encostado no portão por fora não ganha)
		if other ~= owner and other.Parent and dataOf(other) then
			table.insert(ids, other.UserId)
			byId[other.UserId] = other
		end
	end
	-- na saída a loja já esqueceu os passes dele, e a renda de agora sairia só a da máquina: o cofre cheio com o 4x valeria quatro vezes mais. Vale a que a placa mostrava
	local flow = math.max(tonumber(plot:GetAttribute("Flow")) or 0, flowOf(owner) or 0)
	local total = 0
	for uid, share in InvasionRules.OwnerLeft(st.rules, data.Vault, ids, now) do
		local invader = byId[uid]
		if invader and share > 0 then
			total += share
			share = worth(invader, share, owner, flow)
			economy.AddWallet(invader, share)
			if Registry.Ranking then
				pcall(Registry.Ranking.Earned, invader, share)
			end
			Registry.Remotes.Event:FireClient(invader, "OwnerFled", { amount = share })
			notify(invader, "OWNER_FLED", { amount = share }, "good")
		end
	end
	data.Vault = math.max(0, data.Vault - total) -- antes do save final
end

-- Main chama antes do save final e de soltar o terreno
function Invasion.OnPlayerRemoving(player: Player)
	local now = serverNow()
	local index = Registry.Plots and Registry.Plots.IndexOf(player)
	local own = if index then states[index] else nil
	if index and own and own.owner == player then
		-- saiu depois de um roubo mas antes da porta fechar: a proteção pós-roubo só seria gravada no "closed"
		local protectedUntil = InvasionRules.ProtectionOnLeave(own.rules, Inv)
		local data = dataOf(player)
		if protectedUntil and data then
			data.ProtectedUntil = math.max(tonumber(data.ProtectedUntil) or 0, protectedUntil) -- o Main salva depois deste gancho
		end
		ownerFled(index, own, player, now)
		stopDecoders(index, own)
	end
	if index then
		gone[player] = true
		states[index] = nil
	end
	-- invasor saindo: o decodificador dele é perdido
	for i, st in states do
		if st.rules.Working[player.UserId] then
			InvasionRules.Cancel(st.rules, player.UserId)
			local door = builtPart(i, "Door")
			if door then
				effect("Decoder", door, { stop = true, by = player.UserId })
			end
		end
		st.workers[player.UserId] = nil
		st.raiders[player.UserId] = nil
		st.used[player.UserId] = nil
		if st.vaultHolders[player.UserId] then
			st.vaultHolders[player.UserId] = nil
			closePending(i, st, now)
		end
	end
	holds[player] = nil
	lastNotice[player] = nil
end

function Invasion.Init()
	task.spawn(function()
		local last = serverNow()
		while true do
			task.wait(Inv.Tick)
			local now = serverNow()
			local dt = math.clamp(now - last, 0, 1)
			last = now
			for player in gone do
				if not player.Parent then
					gone[player] = nil -- já saiu de vez (o terreno foi solto)
				end
			end
			local plots = Registry.Plots
			if plots then
				for index in plots.Models() do
					local ok, err = pcall(stepPlot, index, now, dt)
					if not ok then
						warn("[Invasion] laço falhou no terreno " .. index .. ":", err)
					end
				end
			end
		end
	end)
end

return Invasion
