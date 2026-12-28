--[[
	Race (servidor): a CORRIDA DO CAMBURÃO (Config.Race; as contas no Shared/RaceRules). De meia em meia hora a perua velha leva quem apertou CORRER até
	o fim da avenida, e todo mundo corre de volta até a boca da praça só com as pernas. Aqui se decide quem larga, quem chegou, o tempo, o empurrão,
	a garrafinha, o prêmio e o recorde; os pórticos, a capivara, as cenas e os números são da tela de cada um (RaceScreen, RaceScene, RaceFX).
	  Race.Step(now)           - um passo (o laço chama; a conferência ao vivo também)
	  Race.Join(player)        - o CORRER do cartão: guarda o lugar dele na perua. Race.Leave(player) - desistiu (antes ou no meio); quem ainda não
	                             correu de verdade a perua devolve para onde o pegou
	  Race.Push(player, press) - o toque da arrancada, na hora que a tela dele diz (o servidor confere)
	  Race.IsRacing(player)    - está correndo? A polícia e os seguranças não o veem, ninguém bate nele nem ele em ninguém, e ele não rouba nada
	                             (perguntam: Escape, Combat, Carry, Shops, Loot, Museum, Cofrao, Invasion, Zipline)
	  Race.Speed(player)       - a velocidade de quem está correndo agora (nil = não está: vale a de sempre). Só o Economy pergunta, e só ele escreve
	A tela lê os atributos. Do Workspace: RaceAt (a hora em que começou a corrida que está valendo), RaceEnd (acabou: os pórticos murcham), RaceLast
	(o tempo de quem acabou de cruzar) e RaceRecord (o recorde de hoje). Do jogador: RaceIn (tem lugar na próxima), Racing, RaceGo (a hora de ele
	sair), RaceTime e RacePlace (como chegou), Medal (até a próxima corrida) e RaceKing (o recorde de hoje é dele: o tênis dourado).
	O recorde de hoje é de todos os servidores (MemoryStore, com a chave do dia de Brasília: some sozinho). Se o serviço falhar, vale o daqui.
]]

local MemoryStoreService = game:GetService("MemoryStoreService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local RaceRules = require(ReplicatedStorage.Shared.RaceRules)
local TreadmillRules = require(ReplicatedStorage.Shared.TreadmillRules)
local GameFolder = script.Parent
local Registry = require(GameFolder.Registry)

local Race = {}

local C = Config.Race
local LATE = 3 -- o servidor só acordou tanto depois da hora (s): a perua não sai mais nesta volta
local KEEP = 3600 -- o recorde fica guardado mais isto depois da meia-noite (s): um servidor com o relógio atrasado não o perde

type Seat = { player: any, character: Model, root: BasePart, humanoid: Humanoid, r: RaceRules.Runner, done: boolean, from: CFrame, cups: number? } -- from = onde a perua o pegou; cups = a hora em que chegou, com as taças por mostrar
type Run = {
	start: number, seats: { Seat }, runners: { RaceRules.Runner }, bottles: { RaceRules.Bottle },
	last: number?, -- a hora da última chegada
	podium: number?, shown: boolean, -- a hora do pódio, e se ele já saiu
	fold: number?, -- a hora em que os pórticos começaram a murchar
}

local run: Run? = nil
local seats: { [any]: Seat } = {} -- quem está correndo agora
local signed: { [any]: number } = {} -- quem apertou CORRER, e para qual corrida
local lastStart: number? = nil
local record: RaceRules.Entry? = nil
local recordDay = 0
local pulled = 0 -- a corrida para a qual o recorde dos outros servidores já foi buscado
local shownAt = 0

-- a hora do servidor (a conferência troca, para uma corrida inteira caber em segundos)
Race.Now = function(): number
	return Workspace:GetServerTimeNow()
end

---------------------------------------------------------------------
-- Ajudantes
---------------------------------------------------------------------

local function dataOf(player: any): any
	local profile = Registry.Data and Registry.Data.Get(player)
	return if profile and not profile.Final then profile.Data else nil
end

local function bodyOf(player: any): (Model?, BasePart?, Humanoid?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character and character.Parent and root and root:IsA("BasePart") and humanoid and humanoid.Health > 0 then
		return character, root, humanoid
	end
	return nil, nil, nil
end

local function notify(player: any, key: string, tone: string)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, {}, tone)
	end
end

local function send(player: any, kind: string, data: any)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.Event:FireClient(player, kind, data)
	end
end

local function try(what: string, fn: (...any) -> ...any, ...: any): any
	local ok, got = pcall(fn, ...)
	if not ok then
		warn("[Race] " .. what .. " falhou:", got)
		return nil
	end
	return got
end

local function refresh(player: any)
	if Registry.Economy then
		try("a velocidade", Registry.Economy.RefreshSpeed, player)
	end
end

-- está na base (ou no salão) de outra pessoa?
local function invading(player: any): boolean
	local plots = Registry.Plots
	if not plots then
		return false
	end
	local own = plots.Of(player)
	for _, plot in plots.Models() do
		if plot ~= own and plots.HolderOf(plot) and plots.IsInside(player, plot) then
			return true
		end
	end
	return false
end

-- por que esta pessoa não pode correr agora (a chave do aviso) ou nil
local function refusal(player: any): string?
	local data, character = dataOf(player), bodyOf(player)
	local escape, zipline, museum, wheel = Registry.Escape, Registry.Zipline, Registry.Museum, Registry.Wheel
	return RaceRules.Refuse({
		Learning = data == nil or (tonumber(data.Tutorial) or 0) <= Config.Tutorial.Steps,
		Down = character == nil or character:GetAttribute("Knocked") == true,
		Carrying = Registry.Carry ~= nil and Registry.Carry.IsCarrying(player) == true,
		Chased = player:GetAttribute("Chased") == true,
		Invading = invading(player),
		Busy = seats[player] ~= nil
			or (escape ~= nil and escape.IsHidden(player))
			or (zipline ~= nil and zipline.IsRiding(player))
			or (wheel ~= nil and wheel.IsRiding(player))
			or (museum ~= nil and museum.Player() == player),
	})
end

---------------------------------------------------------------------
-- O recorde de hoje
---------------------------------------------------------------------

local function show()
	Workspace:SetAttribute("RaceRecord", if record then record.Time else nil)
	for _, player in Players:GetPlayers() do
		player:SetAttribute("RaceKing", if record and record.Id == player.UserId then true else nil)
	end
end

-- busca o dos outros servidores (espera a resposta: sempre numa thread à parte)
local function pull()
	local day = recordDay
	local ok, got = pcall(function()
		return MemoryStoreService:GetHashMap(C.Memory):GetAsync(tostring(day))
	end)
	if not ok then
		warn("[Race] o recorde dos outros servidores não veio (vale o daqui):", got)
	elseif day == recordDay then
		local better = RaceRules.Better(record, got)
		if better then
			record = better
			show()
		end
	end
end

-- manda o daqui; quem chegar com um pior não apaga o melhor de outro servidor
local function push(entry: RaceRules.Entry)
	local day = recordDay
	local ok, err = pcall(function()
		MemoryStoreService:GetHashMap(C.Memory):UpdateAsync(tostring(day), function(old: any)
			return RaceRules.Better(old, entry)
		end, math.ceil(RaceRules.Until(Race.Now())) + KEEP)
	end)
	if not ok then
		warn("[Race] o recorde não foi para os outros servidores:", err)
	end
	pull()
end

local function turnDay(now: number)
	local day = RaceRules.Day(now)
	if day ~= recordDay then
		recordDay, record = day, nil -- meia-noite em Brasília: começa de novo
		show()
		task.spawn(pull)
	end
end

---------------------------------------------------------------------
-- Sair da corrida, por qualquer motivo
---------------------------------------------------------------------

-- tudo volta ao normal para esta pessoa
local function release(seat: Seat)
	seat.done = true
	if seats[seat.player] == seat then
		seats[seat.player] = nil
	end
	seat.player:SetAttribute("Racing", nil)
	seat.player:SetAttribute("RaceGo", nil)
	seat.character:SetAttribute("RaceBoost", nil)
	refresh(seat.player)
end

local function pay(player: any, minutes: number): number
	local data = dataOf(player)
	local money = if data then RaceRules.Money(minutes, Formulas.FarmIncome(data.Farm or 1)) else 0
	if money > 0 and Registry.Economy then
		try("o prêmio", Registry.Economy.AddWallet, player, money)
		if Registry.Ranking then
			try("o ranking", Registry.Ranking.Earned, player, money)
		end
	end
	return money
end

local function saveOf(player: any): any
	local data = dataOf(player)
	if data and type(data.Race) ~= "table" then
		data.Race = { Day = 0, Runs = 0, Best = 0 }
	end
	return if data then data.Race else nil
end

local function log(player: any, place: number, count: number)
	if Registry.Analytics then
		try("o registro", Registry.Analytics.Log, player, C.Event, place, { runners = tostring(count) })
	end
end

-- não chegou: caiu, desistiu, trapaceou ou o tempo acabou ("time": aí a participação vale, para quem correu de verdade)
local function drop(r: Run, seat: Seat, why: string)
	seat.r.Out = seat.r.Out or why
	local money = 0
	if why == "time" and RaceRules.Joined(seat.r) then
		local save = saveOf(seat.player)
		local before = if save then RaceRules.Note(save, recordDay, nil) else C.Prize.Full
		money = pay(seat.player, RaceRules.Prize(nil, false, before))
	end
	release(seat)
	send(seat.player, "RaceOut", { Why = why, Money = money })
	log(seat.player, 0, #r.seats)
end

local function arrive(r: Run, seat: Seat, now: number)
	local me, player = seat.r, seat.player
	local time, place = me.Time :: number, me.Place :: number
	local save = saveOf(player)
	local before, beat = C.Prize.Full, false
	if save then
		before, beat = RaceRules.Note(save, recordDay, time)
	end
	local entry: RaceRules.Entry = { Time = time, Id = player.UserId, Splits = me.Splits }
	local best = RaceRules.Better(record, entry) ~= nil
	if best then
		record = entry
		task.spawn(push, entry)
	end
	r.last = now
	player:SetAttribute("RaceTime", time)
	player:SetAttribute("RacePlace", place)
	release(seat)
	local money = pay(player, RaceRules.Prize(place, beat, before))
	-- >>> VEÍCULOS DA CORRIDA: as taças entram no save agora; a cena do que abriu espera o pódio (tick)
	local cups = if Registry.Rides then try("as taças", Registry.Rides.Won, player, place) else nil
	seat.cups = if cups then now else nil
	-- <<< VEÍCULOS DA CORRIDA
	Workspace:SetAttribute("RaceLast", time)
	show()
	send(player, "RaceFinish", { Time = time, Place = place, Of = #r.seats, Beat = beat, Record = best, Best = if save then save.Best else time, Money = money, Cups = cups })
	log(player, place, #r.seats)
end

---------------------------------------------------------------------
-- A largada
---------------------------------------------------------------------

local function floorAt(x: number, z: number, ignore: { Instance }): number
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true
	local hit = Workspace:Raycast(Vector3.new(x, 10, z), Vector3.new(0, -30, 0), params)
	return if hit then hit.Position.Y else 0
end

-- a perua leva a pessoa (pivot = o quadro novo do boneco)
local function ride(player: any, character: Model, root: BasePart, pivot: CFrame)
	local from = root.Position
	character:PivotTo(pivot)
	root.AssemblyLinearVelocity, root.AssemblyAngularVelocity = Vector3.zero, Vector3.zero
	if Registry.Carry then
		Registry.Carry.Shift(player, root.Position - from) -- quem mexeu nele foi o jogo
	end
end

-- põe a pessoa em pé no lugar dela, olhando para a praça
local function stand(player: any, character: Model, root: BasePart, humanoid: Humanoid, x: number, z: number, ignore: { Instance })
	humanoid.Sit = false
	humanoid:UnequipTools()
	local up = floorAt(x, z, ignore) + (if humanoid.RigType == Enum.HumanoidRigType.R6 then 2 else humanoid.HipHeight) + root.Size.Y / 2 + 0.05
	local at = Vector3.new(x, up, z)
	ride(player, character, root, CFrame.lookAt(at, at - Vector3.xAxis) * root.CFrame:ToObjectSpace(character:GetPivot()))
end

local function begin(start: number, now: number)
	local list = {}
	for player, at in signed do
		if at == start and player.Parent then
			local why = refusal(player)
			if why then
				notify(player, why, "bad") -- pegou um malote, está fugindo...: a perua não espera
			else
				table.insert(list, { player = player, speed = TreadmillRules.Speed(TreadmillRules.LevelOf(dataOf(player))) })
			end
		end
		player:SetAttribute("RaceIn", nil)
	end
	table.clear(signed)
	for _, player in Players:GetPlayers() do -- a medalha vale até a próxima corrida: é agora
		player:SetAttribute("Medal", nil)
	end
	if #list == 0 then
		return
	end
	table.sort(list, function(a, b)
		if a.speed ~= b.speed then
			return a.speed < b.speed
		end
		return a.player.UserId < b.player.UserId
	end)
	local speeds, ignore = {}, {}
	for i, item in list do
		speeds[i] = item.speed
	end
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(ignore, player.Character)
		end
	end
	local waits = RaceRules.Waits(speeds)
	local new: Run = { start = start, seats = {}, runners = {}, bottles = RaceRules.Bottles(start), last = nil, podium = nil, shown = false, fold = nil }
	local names = {}
	for i, item in list do
		local player = item.player
		if Registry.Escape then
			try("largar o que fazia", Registry.Escape.Settle, player) -- desce do skate, solta o que segurava, e ninguém mais o procura
		end
		local character, root, humanoid = bodyOf(player)
		if character and root and humanoid then
			local x, z = RaceRules.Spot(i, #list)
			local go = RaceRules.Go(start) + waits[i]
			local from = character:GetPivot()
			stand(player, character, root, humanoid, x, z, ignore)
			local r = RaceRules.New(item.speed, go, x, z, RaceRules.From(now, go))
			local seat: Seat = { player = player, character = character, root = root, humanoid = humanoid, r = r, done = false, from = from }
			seats[player] = seat
			table.insert(new.seats, seat)
			table.insert(new.runners, r)
			table.insert(names, { Id = player.UserId, Name = player.DisplayName or player.Name, Speed = item.speed, Go = go, X = x, Z = z })
			player:SetAttribute("RaceTime", nil)
			player:SetAttribute("RacePlace", nil)
			player:SetAttribute("RaceGo", go)
			player:SetAttribute("Racing", true)
			refresh(player)
			task.delay(go - now, function() -- na hora exata, sem esperar o laço
				if seats[player] == seat then
					refresh(player)
				end
			end)
		end
	end
	if #new.seats == 0 then
		return
	end
	run = new
	Workspace:SetAttribute("RaceEnd", nil)
	Workspace:SetAttribute("RaceLast", nil)
	Workspace:SetAttribute("RaceAt", start)
	for _, seat in new.seats do
		local save = saveOf(seat.player)
		-- sozinho, corre contra o fantasma do recorde de hoje (uma sombra, só na tela dele)
		send(seat.player, "RaceStart", { Start = start, List = names, Best = if save then save.Best else 0, Ghost = if #names == 1 then record else nil })
	end
end

---------------------------------------------------------------------
-- O pódio e o fim
---------------------------------------------------------------------

-- ainda está ali, sem nada mais urgente? Só para esses a câmera vai ao pódio (os outros veem de longe, se olharem)
local function watching(seat: Seat): boolean
	local player = seat.player
	local character, root = bodyOf(player)
	return seat.r.Time ~= nil
		and character ~= nil
		and character:GetAttribute("Knocked") ~= true
		and math.abs((root :: BasePart).Position.X - C.To) <= C.Podium.Near
		and player:GetAttribute("Chased") ~= true
		and not (Registry.Carry and Registry.Carry.IsCarrying(player))
end

local function podium(r: Run)
	local top = {}
	for _, seat in r.seats do
		local place = seat.r.Place
		if place and place <= 3 and seat.player.Parent then
			top[place] = { Id = seat.player.UserId, Name = seat.player.DisplayName or seat.player.Name, Time = seat.r.Time, Place = place }
			seat.player:SetAttribute("Medal", place)
		end
	end
	local list = {}
	for place = 1, 3 do -- quem saiu do jogo deixa o degrau vazio
		if top[place] then
			table.insert(list, top[place])
		end
	end
	if #list == 0 then
		return
	end
	local watch = {}
	for _, seat in r.seats do
		watch[seat.player] = watching(seat)
	end
	for _, player in Players:GetPlayers() do
		send(player, "RacePodium", { List = list, Watch = watch[player] == true })
	end
end

local function tick(r: Run, now: number)
	for _, seat in r.seats do
		if seat.done then
			continue
		end
		local character, root = bodyOf(seat.player)
		if character ~= seat.character or root == nil then
			drop(r, seat, "died")
			continue
		end
		local at = root.Position
		local seen = RaceRules.See(seat.r, at.X, at.Z, now, r.bottles)
		if seen.Out then
			notify(seat.player, "RACE_FAST", "bad")
			drop(r, seat, seen.Out)
			continue
		end
		if seen.Bottle then
			character:SetAttribute("RaceBoost", now + C.Bottle.Seconds)
		end
		if not seen.Finish and math.abs(seat.humanoid.WalkSpeed - (Race.Speed(seat.player) or 0)) > 0.01 then
			refresh(seat.player) -- saiu, ganhou um empurrão ou ele acabou
		end
	end
	RaceRules.Rank(r.runners)
	for _, seat in r.seats do
		if not seat.done and seat.r.Place then
			arrive(r, seat, now)
		end
	end

	local active = false
	for _, seat in r.seats do
		if not seat.done then
			if now >= RaceRules.Over(r.start) then
				drop(r, seat, "time")
			else
				active = true
			end
		end
	end
	if r.last and not r.podium and not (active and RaceRules.Waiting(r.runners, now)) then
		r.podium = math.max(now, r.last + C.Podium.Wait)
	end
	if r.podium and not r.shown and now >= r.podium then
		r.shown = true
		podium(r)
	end
	-- >>> VEÍCULOS DA CORRIDA: acabou o pódio, cai do céu o que as taças abriram (quem chegou depois dele: um instante depois de chegar)
	for _, seat in r.seats do
		if seat.cups and r.podium and now >= math.max(r.podium + C.Podium.Time, seat.cups + C.Podium.Wait) then
			seat.cups = nil
			try("a cena das taças", Registry.Rides.Show, seat.player)
		end
	end
	-- <<< VEÍCULOS DA CORRIDA
	if not r.fold and not active and (r.last == nil or (r.podium ~= nil and now >= r.podium + C.Podium.Time)) then
		r.fold = now
		Workspace:SetAttribute("RaceEnd", now)
	end
	if r.fold and now >= r.fold + C.Fold then
		run = nil
		Workspace:SetAttribute("RaceAt", nil)
		Workspace:SetAttribute("RaceEnd", nil)
		Workspace:SetAttribute("RaceLast", nil)
	end
end

---------------------------------------------------------------------
-- O que os outros chamam
---------------------------------------------------------------------

function Race.IsRacing(player: any): boolean
	return seats[player] ~= nil
end

function Race.Speed(player: any): number?
	local seat = seats[player]
	if not seat then
		return nil
	end
	local now = Race.Now()
	return if now < seat.r.Go then 0 else seat.r.Speed * RaceRules.Times(seat.r, now)
end

function Race.Join(player: any): boolean
	local now = Race.Now()
	local at = RaceRules.Next(now)
	if not RaceRules.Card(now, at) then
		return false
	end
	local why = refusal(player)
	if why then
		notify(player, why, "bad")
		return false
	end
	signed[player] = at
	player:SetAttribute("RaceIn", at)
	return true
end

function Race.Leave(player: any)
	signed[player] = nil
	player:SetAttribute("RaceIn", nil)
	local seat = seats[player]
	if seat and run then
		local character, root = bodyOf(player)
		if RaceRules.Back(seat.r) and character == seat.character and root then
			ride(player, seat.character, root, seat.from)
		end
		drop(run, seat, "left")
	end
end

function Race.Push(player: any, press: any)
	local seat = seats[player]
	local now = Race.Now()
	local measured, ping = pcall(function()
		return player:GetNetworkPing() -- quem mede é o servidor: a tela não escolhe o atraso dela
	end)
	local result = if seat then RaceRules.Push(seat.r, press, now, if measured then ping else nil) else nil
	if not seat or not result then
		return
	end
	if result == "hit" then
		seat.character:SetAttribute("RaceBoost", math.max(now, seat.r.Go) + C.Dash.Seconds)
		refresh(player)
	end
	send(player, "RaceDash", { Result = result })
end

function Race.Step(now: number)
	turnDay(now)
	local next = RaceRules.Next(now)
	if RaceRules.Card(now, next) and pulled ~= next then
		pulled = next
		task.spawn(pull) -- o recorde dos outros servidores chega antes da largada
	end
	local start = next - C.Every
	if lastStart ~= start then
		local due = lastStart ~= nil and now - start < LATE and run == nil
		lastStart = start
		if due then
			begin(start, now)
		end
	end
	if now - shownAt >= 1 or now < shownAt then -- quem entrou agora também pode ser o dono do recorde
		shownAt = now
		show()
	end
	if run then
		tick(run, now)
	end
end

function Race.OnPlayerRemoving(player: any)
	signed[player] = nil
	local seat = seats[player]
	if seat then
		seat.r.Out = seat.r.Out or "left"
		seat.done = true
		seats[player] = nil
	end
end

function Race.Init()
	Registry.Remotes.Race.OnServerEvent:Connect(function(player: Player, what: any, value: any)
		if what == "Dash" then
			if Registry.RateLimit.Allow(player, "RaceDash", C.Rate) then
				Race.Push(player, value)
			end
		elseif (what == "Join" or what == "Leave") and Registry.RateLimit.Allow(player, "Race", C.Rate) then
			Race[what](player)
		end
	end)
	task.spawn(function()
		while true do
			local ok, err = pcall(Race.Step, Race.Now())
			if not ok then
				warn("[Race]", err)
			end
			task.wait(C.Check)
		end
	end)
end

return Race
