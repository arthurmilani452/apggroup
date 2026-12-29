--[[
	Robo (servidor): o DELEGADO ROBÔ (Config.Robo; as contas no Shared/RoboRules), o chefão dos sábados. De meia em meia hora ele toma o lugar de um
	carro-forte: cai do céu no meio da avenida, na boca da praça, e o servidor inteiro bate junto. Os golpes dele são sempre avisados no chão; quem leva
	cai sentado, escorrega ou levanta os braços por um instante: não perde nada, não vai preso, e na praça ninguém leva. Quem bateu ganha dinheiro e,
	uma vez por sábado, uma peça do MINI DELEGADO. Quem ainda está na lição, passa com o malote ou está correndo não é da briga: ele nem olha.
	  Robo.Hitbox(): BasePart?                     - onde bater nele agora (nil = não está, está caindo do céu, caiu ou está indo embora)
	  Robo.Hit(player, weaponId, damage): (boolean, boolean) - uma pancada que o Combat já conferiu: contou?, foi na hora boa?
	  Robo.Behind(from, vector): RaycastResult?    - o tiro que passou por alguém da turma acerta nele?
	  Robo.Held(player): boolean                   - acabou de levar um golpe dele: por um instante não ataca
	  Robo.Busy(): boolean                         - está na rua, ou chega em um minuto (quem fecha a rua espera)
	  Robo.Step(now)                               - um passo (o laço chama; a conferência ao vivo também)
	  Robo.Now()                                   - começa agora, sem esperar a hora (a conferência ao vivo e o Studio)
	Os modelos dele no Blender (Config.Robo.Lend) moram no servidor (ModelNames.ServerOnly) e são emprestados: do aviso até ele ir embora, uma cópia de cada
	um fica no Models3D de todos; o resto da semana não pesa no celular de ninguém.
	A tela desenha pelos atributos do Workspace.DelegadoRobo: Start, Phase, Since, Life, X, Z, Yaw, Act (o golpe: RoboRules.Pack), Lying (as rosquinhas
	paradas) e Top. Para uma pessoa só, o Event "Robo": { Kind = "Caught" | "Ate" | "Prize", ... }.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local MalaRules = require(ReplicatedStorage.Shared.MalaRules)
local RoboRules = require(ReplicatedStorage.Shared.RoboRules)
local GameFolder = script.Parent
local Registry = require(GameFolder.Registry)

local Robo = {}

local C = Config.Robo
local TICK = 0.1

local run: RoboRules.Run? = nil
local model: Model? = nil
local hitbox: BasePart? = nil
local nextAt = 0
local clock = 0 -- a hora do último passo
local warnedFor = 0 -- a vinda que já foi avisada
local held: { [Player]: number } = {} -- até quando cada um está no chão (ou de braços para cima)
local dice = Random.new()
local lent: { [string]: Instance } = {} -- as cópias que estão com as telas

local function roll(): number
	return dice:NextNumber()
end

local function try(what: string, fn: (...any) -> ...any, ...: any)
	local ok, err = pcall(fn, ...)
	if not ok then
		warn("[Robo] " .. what .. " falhou:", err)
	end
end

local function dataOf(player: Player): any
	local profile = Registry.Data and Registry.Data.Get(player)
	return if profile then profile.Data else nil
end

local function saveOf(data: any): any
	if type(data.Robo) ~= "table" then
		data.Robo = { Parts = 0, Day = 0 }
	end
	return data.Robo
end

local function learning(player: Player): boolean
	local data = dataOf(player)
	return data == nil or (tonumber(data.Tutorial) or 0) <= Config.Tutorial.Steps
end

local function tell(player: Player, key: string, kind: string)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, {}, kind)
	end
end

local function send(player: Player, data: any)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.Event:FireClient(player, "Robo", data)
	end
end

local function bodyOf(player: Player): (Model?, BasePart?, Humanoid?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character and character.Parent and root and root:IsA("BasePart") and humanoid then
		return character, root, humanoid
	end
	return nil, nil, nil
end

-- é da briga? Quem passa levando o malote, foge da polícia, está escondido, correndo ou na lição (e ainda não bateu nele) só passa
local function playing(player: Player, character: Model, r: RoboRules.Run): boolean
	if character:GetAttribute("Knocked") == true or (tonumber(character:GetAttribute("Carrying")) or 0) > 0 or player:GetAttribute("Chased") == true then
		return false
	end
	if (Registry.Race and Registry.Race.IsRacing(player)) or (Registry.Wheel and Registry.Wheel.IsRiding(player)) then
		return false
	end
	if Registry.Escape and Registry.Escape.IsHidden(player) then
		return false
	end
	return r.Hits[player.UserId] ~= nil or not learning(player)
end

type Fighter = { Id: number, X: number, Z: number, Y: number, Player: Player, Character: Model, Root: BasePart }

local function people(r: RoboRules.Run): { Fighter }
	local list = {}
	for _, player in Players:GetPlayers() do
		local character, root, humanoid = bodyOf(player)
		if character and root and humanoid then
			local at = root.Position
			if RoboRules.Inside(at.X, at.Z) and playing(player, character, r) then
				local tall = if humanoid.HipHeight > 0.5 then humanoid.HipHeight + root.Size.Y / 2 else 3
				table.insert(list, { Id = player.UserId, X = at.X, Z = at.Z, Y = at.Y - tall, Player = player, Character = character, Root = root })
			end
		end
	end
	return list
end

---------------------------------------------------------------------
-- O que a tela lê
---------------------------------------------------------------------

local function set(name: string, value: any)
	local m = model
	if m and m:GetAttribute(name) ~= value then
		m:SetAttribute(name, value)
	end
end

local function lying(r: RoboRules.Run)
	local out = {}
	for _, one in r.Lying do
		table.insert(out, string.format("%d,%.2f,%.2f,%.2f", one.Id, one.X, one.Z, one.Till))
	end
	set("Lying", if #out > 0 then table.concat(out, ";") else nil)
end

local function show(r: RoboRules.Run)
	set("X", r.X)
	set("Z", r.Z)
	set("Yaw", r.Yaw)
	set("Since", r.Since)
	set("Act", if r.Act then RoboRules.Pack(r.Act) else nil)
	set("Phase", r.Phase)
end

local function boxAt(r: RoboRules.Run, now: number): CFrame
	local x, z, yaw = RoboRules.Place(r, now)
	return CFrame.new(x, C.Height / 2, z) * CFrame.Angles(0, yaw, 0)
end

local function begin(now: number)
	local r = RoboRules.New(now)
	local m = Instance.new("Model")
	m.Name = "DelegadoRobo"
	local box = Instance.new("Part")
	box.Name = "Hitbox"
	box.Size = Vector3.new(C.Box[1], C.Height, C.Box[2])
	box.Anchored, box.CanCollide, box.CanTouch, box.CastShadow = true, false, false, false
	box.Transparency = 1
	box:SetAttribute("Robo", true) -- o Combat: a pancada e o tiro param nele
	box.CFrame = boxAt(r, now)
	box.Parent = m
	m.PrimaryPart = box
	run, model, hitbox = r, m, box
	m:SetAttribute("Start", now)
	m:SetAttribute("Life", 1)
	show(r)
	m.Parent = Workspace
end

-- a cada passo, pelo que está acontecendo: acabe como acabar, as cópias saem; e o modelo que o Models só carregou depois entra no passo seguinte
local function lend(on: boolean)
	local store, shared = ServerStorage:FindFirstChild("Models3D"), ReplicatedStorage:FindFirstChild("Models3D")
	for _, name in C.Lend do
		local copy = lent[name]
		if copy and not on then
			copy:Destroy()
			lent[name] = nil
		elseif on and not copy and store and shared and not shared:FindFirstChild(name) then
			local original = store:FindFirstChild(name)
			if original then
				local new = original:Clone()
				new.Parent = shared
				lent[name] = new
			end
		end
	end
end

local function finish()
	if model then
		model:Destroy()
	end
	run, model, hitbox = nil, nil, nil
end

---------------------------------------------------------------------
-- Quem levou
---------------------------------------------------------------------

local DEFS = { Stomp = C.Stomp, Donut = C.Donut, Siren = nil :: any }

local function caught(who: Fighter, hit: any, now: number)
	local seconds = C.Caught[hit.What]
	held[who.Player] = now + seconds
	-- no chão ninguém bate nele, nem a polícia pega: levar do robô nunca custa nada
	local safe = tonumber(who.Character:GetAttribute("ProtectedUntil")) or 0
	who.Character:SetAttribute("ProtectedUntil", math.max(safe, now + seconds + 1))
	local def = DEFS[hit.What]
	local velocity = nil
	if def then
		local away = Vector3.new(who.X - hit.X, 0, who.Z - hit.Z)
		local out = if away.Magnitude > 0.2 then away.Unit else Vector3.new(1, 0, 0)
		velocity = out * def.Push + Vector3.yAxis * def.Lift
	end
	send(who.Player, { Kind = "Caught", What = hit.What, Seconds = seconds, Velocity = velocity })
	if Registry.Remotes then -- as outras telas mostram a pessoa caindo (a dela já sabe)
		Registry.Remotes.Effect:FireAllClients("RoboCaught", who.Root.Position, { on = who.Character, what = hit.What, seconds = seconds, id = who.Id })
	end
	if Registry.Escape then -- levou um golpe, cai: do veículo da corrida e do skate, como em qualquer briga (o Combat avisa do mesmo jeito)
		try("a queda do veículo", Registry.Escape.OnHit, who.Player)
	end
end

local function eat(who: Fighter, id: number)
	local most = tonumber(who.Character:GetAttribute("MaxStamina")) or 0
	if most > 0 then
		who.Character:SetAttribute("Stamina", most)
	end
	send(who.Player, { Kind = "Ate", Id = id })
	if Registry.Remotes then
		Registry.Remotes.Effect:FireAllClients("RoboAte", who.Root.Position, { on = who.Character, id = who.Id })
	end
end

---------------------------------------------------------------------
-- O prêmio
---------------------------------------------------------------------

local function settle(r: RoboRules.Run, won: boolean, now: number)
	local list = RoboRules.Settle(r)
	if not list then
		return -- já pagou
	end
	local top = if won then RoboRules.Top(r) else nil
	set("Top", top) -- antes do Phase: a tela lê os dois juntos
	local day = RoboRules.Day(now)
	for _, player in Players:GetPlayers() do
		local data = if table.find(list, player.UserId) then dataOf(player) else nil
		if not data then
			continue
		end
		local save = saveOf(data)
		local prize = RoboRules.Prize(save, day, won, Formulas.FarmIncome(data.Farm or 1), MalaRules.Zone(data.Weapons))
		RoboRules.Keep(save, day, prize) -- a peça e o dia antes do dinheiro: um erro no meio nunca dá duas
		if Registry.Economy then
			try("o prêmio", Registry.Economy.AddWallet, player, prize.Money)
			if Registry.Ranking then
				try("o ranking", Registry.Ranking.Earned, player, prize.Money)
			end
		end
		if won and Registry.Gangs then -- o Delegado Robô caiu: os pontos do bando de cada um que bateu
			try("a quadrilha", Registry.Gangs.Score, player, "Robot")
		end
		local plot = Registry.Plots and Registry.Plots.Of(player)
		if plot then
			plot:SetAttribute("RoboParts", save.Parts) -- o MINI DELEGADO, no salão da casa
		end
		send(player, { Kind = "Prize", Won = won, Money = prize.Money, Part = prize.Part, Left = prize.Left, Have = RoboRules.Parts(save), Top = top == player.UserId and #list > 1 })
		if Registry.Analytics then
			Registry.Analytics.Log(player, C.Event, #list, { won = if won then "yes" else "no", first = if prize.First then "yes" else "no" })
			if prize.Part then
				Registry.Analytics.Log(player, C.EventPart, prize.Part, { part = C.Parts[prize.Part] })
			end
		end
	end
end

---------------------------------------------------------------------
-- O que os outros chamam
---------------------------------------------------------------------

function Robo.Hitbox(): BasePart?
	local r = run
	return if r and r.Phase == "fight" and r.Life > 0 then hitbox else nil
end

function Robo.Busy(): boolean
	return run ~= nil or clock >= nextAt - C.Counter
end

function Robo.Held(player: Player): boolean
	return (held[player] or 0) > Workspace:GetServerTimeNow()
end

function Robo.Behind(from: Vector3, vector: Vector3): RaycastResult?
	local box = Robo.Hitbox()
	if not box then
		return nil
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { box }
	return Workspace:Raycast(from, vector, params)
end

function Robo.Hit(player: Player, weaponId: string, damage: number, part: number?): (boolean, boolean)
	local r = run
	local _, root = bodyOf(player)
	if not r or not root then
		return false, false
	end
	local now = Workspace:GetServerTimeNow()
	local counted, broke, good = RoboRules.Strike(r, player.UserId, weaponId, damage, now, root.Position.X, root.Position.Z, part)
	if not counted then
		return false, false
	end
	set("Life", r.Life)
	if broke then
		settle(r, true, now)
		show(r)
	end
	return true, good
end

---------------------------------------------------------------------
-- O relógio
---------------------------------------------------------------------

local last = 0

function Robo.Step(now: number)
	local before = last
	clock, last = now, now
	lend(Robo.Busy())
	local r = run
	if #Players:GetPlayers() == 0 then
		if r then
			finish()
		end
		nextAt = RoboRules.Next(now) -- servidor vazio: esta vinda não acontece
		return
	end
	if not r then
		if now >= nextAt then
			nextAt = RoboRules.Next(now)
			begin(now)
		elseif now >= nextAt - C.Counter and warnedFor ~= nextAt then
			warnedFor = nextAt
			for _, player in Players:GetPlayers() do
				if not learning(player) then
					tell(player, "ROBO_SOON", "info")
				end
			end
		end
		return
	end
	local list = people(r)
	local what = RoboRules.Tick(r, now, list, roll)
	if what == "gone" then
		finish()
		return
	end
	if what == "leave" then
		settle(r, false, now)
	end
	if what then
		show(r)
		lying(r)
	end
	if r.Phase ~= "fight" then
		return
	end
	if hitbox and r.Act then
		hitbox.CFrame = boxAt(r, now)
	end
	for _, hit in RoboRules.Catch(r, before, now, list) do
		for _, who in list do
			if who.Id == hit.Id then
				try("o golpe", caught, who, hit, now)
			end
		end
	end
	local plates = #r.Lying
	if plates > 0 then
		for _, who in list do
			local id = if held[who.Player] and held[who.Player] > now then nil else RoboRules.Eat(r, now, who.X, who.Z)
			if id then
				try("a rosquinha", eat, who, id)
			end
		end
		if #r.Lying ~= plates then
			lying(r)
		end
	end
end

function Robo.Now()
	nextAt = 0
end

function Robo.OnPlayerRemoving(player: Player)
	held[player] = nil
end

function Robo.Init()
	nextAt = RoboRules.Next(Workspace:GetServerTimeNow())
	task.spawn(function()
		while true do
			task.wait(TICK)
			local ok, err = pcall(Robo.Step, Workspace:GetServerTimeNow())
			if not ok then
				warn("[Robo]", err)
			end
		end
	end)
end

return Robo
