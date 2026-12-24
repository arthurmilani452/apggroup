--[[
	Hacker: a tranca de pistões da porta da frente das lojas grandes do Deserto em diante (Config.Hacker; as contas no Shared/HackRules; a
	porta em si é do ShopDoors). O prompt da porta, para quem está do lado de fora, cai em Hacker.Begin: a pessoa pega o primeiro pistão livre
	e recebe uma rodada do desafio (Event "HackRound"); cada resposta vem pelo HackKey, e quem decide se está certa é o servidor.
	- Venceu: o pistão desce, a pessoa ganha o bônus dele no próximo malote desta loja e o desafio do próximo pistão começa sozinho. Dois
	  amigos mexem ao mesmo tempo, um pistão cada. Todos no chão: a loja abre para todo mundo por Open s, com as folhas abertas.
	- Errou ou demorou: toca o alarme da loja (Shops.StartAlarm) e a mesma pessoa tenta de novo depois de Retry s. Os pistões que já desceram
	  ficam; sem ninguém mexendo por ResetAfter s, sobem.
	- Longe, tonto, com malote ou fora do jogo: a rodada acaba sem alarme e o pistão fica livre para outro.
	- Trancada, quem já estava lá dentro fica e sai quando quiser (a porta abre por dentro). Quem aparecer lá dentro sem ter passado pela porta
	  aberta (cliente modificado) volta para a calçada, e nem o caixa nem a vitrine valem para ele (MayRob).
	Atributos (o servidor escreve, a tela lê): na loja, Lock (um sinal por pistão: "0" em pé, "1" alguém mexendo, "2" no chão) e LockOpen (até
	quando fica aberta, no relógio do servidor; 0 = trancada); no personagem, Hacking (a loja em que ele está mexendo).
	  Hacker.Begin(player, shopId)          o prompt da porta
	  Hacker.Answer(player, id, step, a, b) a resposta (nada do que chega é confiável); step "stop" = fechou a tela
	  Hacker.MayRob(player, shopId)         o caixa e a vitrine desta loja valem para ele agora?
	  Hacker.Prize(player, shopId, amount)  o malote dele, com o bônus dos pistões que baixou
	  Hacker.Spend(player, shopId)          o malote saiu: o bônus acabou
	  Hacker.Step(now)                      um passo do laço
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local HackRules = require(ReplicatedStorage.Shared.HackRules)
local Rng = require(ReplicatedStorage.Shared.Rng)
local Registry = require(script.Parent.Registry)

local Hacker = {}

local H = Config.Hacker
local SINK = 0.55 -- as folhas só abrem depois que o último pistão some no chão (s)
local UP, BUSY, DOWN = "0", "1", "2"

type Lock = {
	id: string,
	def: any,
	shop: Model,
	center: BasePart,
	out: Vector3, -- para a rua
	side: Vector3,
	pistons: { string },
	openUntil: number, -- 0 = trancada
	lockedAt: number,
	touched: number, -- a última vez que alguém mexeu
	warned: boolean,
	inside: { [Player]: boolean }, -- quem pode estar lá dentro com a porta trancada
	bonus: { [Player]: number }, -- pistões que a pessoa baixou e ainda não viraram malote
}
type Run = { player: Player, lock: Lock, piston: number, round: HackRules.Round?, id: number, nextAt: number, tried: boolean }

local locks: { [string]: Lock } = {}
local runs: { [Player]: Run } = {}
local rng: any = nil
local serial = 0 -- o número da rodada: a resposta de uma que já acabou não vale para a seguinte

---------------------------------------------------------------------
-- Ajudantes
---------------------------------------------------------------------

local function clock(): number
	return Workspace:GetServerTimeNow()
end

local function notify(player: Player, key: string, args: { [string]: any }?, kind: string?)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, args, kind)
	end
end

local function send(player: Player, kind: string, data: any)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.Event:FireClient(player, kind, data)
	end
end

local function rootOf(player: Player): BasePart?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function isKnocked(player: Player): boolean
	return player.Character ~= nil and player.Character:GetAttribute("Knocked") == true
end

local function zoneOf(lock: Lock, player: Player): string
	local root = rootOf(player)
	if not root then
		return "out"
	end
	local d = root.Position - lock.center.Position
	return HackRules.Zone(d:Dot(lock.side), d.Y, d:Dot(lock.out))
end

local function publish(lock: Lock)
	lock.shop:SetAttribute("Lock", table.concat(lock.pistons))
	lock.shop:SetAttribute("LockOpen", lock.openUntil)
end

local function firstWith(lock: Lock, state: string): number?
	return table.find(lock.pistons, state)
end

-- ainda dá para levar alguma coisa desta loja nesta rodada do estoque? (abrir uma loja vazia só gastaria o tempo da pessoa)
local function hasLoot(lock: Lock): boolean
	if lock.shop:GetAttribute("Closed") ~= true then
		return true
	end
	local items = lock.shop:FindFirstChild("LootItems")
	for _, item in if items then items:GetChildren() else {} do
		if item:GetAttribute("Taken") ~= true and item:GetAttribute("Absent") ~= true then
			return true
		end
	end
	return false
end

-- a primeira vez da pessoa nesta loja: um pouco mais de tempo e a dica na tela
local function isFirst(player: Player, shopId: string): boolean
	local profile = Registry.Data and Registry.Data.Get(player)
	local stats = profile and profile.Data and profile.Data.Stats
	local robbed = type(stats) == "table" and stats.ShopsRobbed
	return not (type(robbed) == "table" and robbed[shopId] == true)
end

---------------------------------------------------------------------
-- A rodada de uma pessoa
---------------------------------------------------------------------

local function dropPiston(r: Run)
	if r.round and r.lock.pistons[r.piston] == BUSY then
		r.lock.pistons[r.piston] = UP
		publish(r.lock)
	end
	r.round = nil
end

local function finish(r: Run, reason: string)
	if runs[r.player] ~= r then
		return
	end
	runs[r.player] = nil -- primeiro: outra resposta no mesmo instante não encontra nada
	dropPiston(r)
	r.lock.touched = clock()
	local character = r.player.Character
	if character then
		character:SetAttribute("Hacking", nil)
	end
	local pistons = r.lock.bonus[r.player] or 0
	send(r.player, "HackEnd", { reason = reason, shop = r.lock.id, percent = HackRules.Percent(r.lock.id, pistons), open = r.lock.openUntil })
	if reason == "away" then
		notify(r.player, "HACK_AWAY", nil, "bad")
	end
end

local function begin(r: Run, now: number)
	local lock = r.lock
	local k = firstWith(lock, UP)
	if not k then
		r.piston = 0 -- os amigos estão nos últimos: espera a porta abrir, ou um deles desistir
		r.nextAt = now + H.Pause
		send(r.player, "HackWait", { shop = lock.id })
		return
	end
	serial += 1
	r.id, r.piston, r.tried = serial, k, false
	lock.pistons[k] = BUSY
	lock.touched = now
	publish(lock)
	local first = isFirst(r.player, lock.id)
	local round = HackRules.New(lock.def.Game, k, rng, now, if first then H.First else 0)
	r.round = round
	local view = HackRules.View(round)
	view.id, view.shop, view.piston, view.pistons, view.first = r.id, lock.id, k, lock.def.Pistons, first
	view.percent = HackRules.Percent(lock.id, lock.bonus[r.player] or 0)
	send(r.player, "HackRound", view)
end

local function unlock(lock: Lock, now: number)
	lock.openUntil = now + H.Open
	lock.warned = false
	publish(lock)
	for _, r in runs do
		if r.lock == lock then
			finish(r, "open")
		end
	end
	task.delay(SINK, function()
		if lock.openUntil > 0 and Registry.ShopDoors then
			Registry.ShopDoors.Hold(lock.id, true)
		end
	end)
end

local function win(r: Run, now: number)
	local lock = r.lock
	lock.pistons[r.piston] = DOWN
	lock.touched = now
	lock.bonus[r.player] = (lock.bonus[r.player] or 0) + 1
	r.round = nil
	publish(lock)
	send(r.player, "HackDown", { id = r.id, piston = r.piston, percent = HackRules.Percent(lock.id, lock.bonus[r.player]) })
	for _, state in lock.pistons do
		if state ~= DOWN then
			r.nextAt = now + H.Pause
			return
		end
	end
	unlock(lock, now)
end

local function lose(r: Run, reason: string, now: number)
	local tried = r.tried
	dropPiston(r)
	r.lock.touched = now
	r.nextAt = now + H.Retry
	if Registry.Shops then
		Registry.Shops.StartAlarm(r.lock.id)
	end
	send(r.player, "HackFail", { id = r.id, reason = reason, retry = if tried then r.nextAt else 0 })
	if not tried then
		finish(r, "idle") -- nem tocou na tela: não fica tocando o alarme sozinha
	end
end

---------------------------------------------------------------------
-- O que chega da pessoa
---------------------------------------------------------------------

function Hacker.Begin(player: Player, shopId: string)
	local lock = locks[shopId]
	if not lock or lock.openUntil > 0 or runs[player] then
		return
	end
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "HackBegin", Config.Robbery.RateLimit) then
		return
	end
	local root = rootOf(player)
	if not root or (root.Position - lock.center.Position).Magnitude > H.Leave or zoneOf(lock, player) == "in" then
		return
	end
	if Registry.Carry and Registry.Carry.IsCarrying(player) then
		notify(player, "ROB_CARRYING", nil, "bad")
		return
	end
	if isKnocked(player) then
		notify(player, "ROB_KNOCKED", nil, "bad")
		return
	end
	if not hasLoot(lock) then
		notify(player, "SHOP_FECHADA", nil, "bad")
		return
	end
	if not firstWith(lock, UP) then
		notify(player, "HACK_BUSY", nil, "info")
		return
	end
	local r: Run = { player = player, lock = lock, piston = 0, round = nil, id = 0, nextAt = 0, tried = false }
	runs[player] = r
	if player.Character then
		player.Character:SetAttribute("Hacking", shopId)
	end
	begin(r, clock())
end

function Hacker.Answer(player: Player, id: any, step: any, a: any, b: any)
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "HackKey", H.AnswerRate) then
		return
	end
	local r = runs[player]
	if not r then
		return
	end
	if step == "stop" then
		finish(r, "stop")
		return
	end
	local round = r.round
	if not round or id ~= r.id then
		return
	end
	local now = clock()
	local result = HackRules.Answer(round, step, a, b, now)
	if result == "bad" or result == "stale" then
		return
	end
	r.tried = r.tried or result ~= "late"
	if result == "won" then
		win(r, now)
	elseif result == "wrong" or result == "late" then
		lose(r, result, now)
	else
		send(player, "HackNext", { id = r.id, step = round.Step }) -- a tela já mostrou o acerto; isto acerta o passo se ela discordou
	end
end

---------------------------------------------------------------------
-- O caixa e a vitrine
---------------------------------------------------------------------

function Hacker.MayRob(player: Player, shopId: string): boolean
	local lock = locks[shopId]
	if not lock or lock.openUntil > 0 then
		return true
	end
	return lock.inside[player] == true and zoneOf(lock, player) == "in"
end

function Hacker.Prize(player: Player, shopId: string, amount: number): number
	local lock = locks[shopId]
	return if lock then HackRules.Prize(shopId, amount, lock.bonus[player] or 0) else amount
end

function Hacker.Spend(player: Player, shopId: string)
	local lock = locks[shopId]
	if lock then
		lock.bonus[player] = nil
	end
end

---------------------------------------------------------------------
-- O laço
---------------------------------------------------------------------

local function stepRun(r: Run, now: number)
	local root = rootOf(r.player)
	if not root or isKnocked(r.player) then
		finish(r, "knocked")
	elseif (root.Position - r.lock.center.Position).Magnitude > H.Leave or zoneOf(r.lock, r.player) == "in" then
		finish(r, "away")
	elseif Registry.Carry and Registry.Carry.IsCarrying(r.player) then
		finish(r, "stop") -- pegou o malote de alguém na calçada
	elseif r.round then
		if HackRules.Late(r.round, now) then
			r.round.Done = true
			lose(r, "late", now)
		end
	elseif now >= r.nextAt then
		if r.piston ~= 0 or firstWith(r.lock, UP) then
			begin(r, now)
		end
	end
end

local function close(lock: Lock, now: number)
	lock.openUntil = 0
	lock.lockedAt = now
	lock.touched = now
	table.clear(lock.inside)
	for _, player in Players:GetPlayers() do
		if zoneOf(lock, player) ~= "out" then
			lock.inside[player] = true
		else
			lock.bonus[player] = nil -- o bônus é desta abertura
		end
	end
	for k in lock.pistons do
		lock.pistons[k] = UP
	end
	publish(lock)
	if Registry.ShopDoors then
		Registry.ShopDoors.Hold(lock.id, false)
	end
end

local function stepOpen(lock: Lock, now: number)
	local left = lock.openUntil - now
	if left <= H.Warn and not lock.warned then
		lock.warned = true
		for _, player in Players:GetPlayers() do
			local root = rootOf(player)
			if root and (zoneOf(lock, player) ~= "out" or (root.Position - lock.center.Position).Magnitude <= H.Leave) then
				notify(player, "HACK_CLOSING", { time = H.Warn }, "bad")
			end
		end
	end
	if left > 0 then
		return
	end
	for _, player in Players:GetPlayers() do
		if left > -H.Wait and zoneOf(lock, player) == "door" then
			return -- tem gente no vão: a porta espera um pouco
		end
	end
	close(lock, now)
end

local function stepLocked(lock: Lock, now: number)
	-- ninguém mexendo há um tempo: os pistões que tinham descido sobem
	if now - lock.touched > H.ResetAfter and firstWith(lock, DOWN) and not firstWith(lock, BUSY) then
		for k in lock.pistons do
			lock.pistons[k] = UP
		end
		table.clear(lock.bonus)
		publish(lock)
	end
	for _, player in Players:GetPlayers() do
		local zone = zoneOf(lock, player)
		local may = HackRules.Pass(lock.inside[player] == true, zone, false)
		if zone == "in" and not may and now - lock.lockedAt > H.LockGrace then
			-- lá dentro sem ter passado pela porta aberta: volta para a calçada
			local root, character = rootOf(player), player.Character
			if root and character then
				local spot = lock.center.Position + lock.out * H.Out
				character:PivotTo(CFrame.new(spot.X, root.Position.Y + 0.5, spot.Z) * character:GetPivot().Rotation)
			end
		elseif zone == "in" and not may then
			may = true -- acabou de trancar: quem cruzou o vão neste instante passou
		end
		lock.inside[player] = if may then true else nil
	end
end

function Hacker.Step(now: number)
	for _, r in runs do
		stepRun(r, now)
	end
	for _, lock in locks do
		if lock.openUntil > 0 then
			stepOpen(lock, now)
		else
			stepLocked(lock, now)
		end
	end
end

function Hacker.OnPlayerRemoving(player: Player)
	local r = runs[player]
	if r then
		finish(r, "stop")
	end
	for _, lock in locks do
		lock.inside[player], lock.bonus[player] = nil, nil
	end
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------

function Hacker.Init()
	rng = Rng.new(math.floor(os.clock() * 1e6) + os.time())
	local folder = Workspace:FindFirstChild("Shops")
	for id, def in H.Shops do
		local shop = folder and folder:FindFirstChild(id)
		local front = shop and shop:FindFirstChild("FrontDoor")
		local center = front and front:FindFirstChild("Center")
		if not (shop and shop:IsA("Model") and center and center:IsA("BasePart")) then
			warn("[Hacker] " .. id .. ": sem porta da frente, fica destrancada")
			continue
		end
		local function flat(v: Vector3): Vector3
			return Vector3.new(v.X, 0, v.Z).Unit
		end
		local lock: Lock = {
			id = id, def = def, shop = shop, center = center, out = flat(center.CFrame.LookVector), side = flat(center.CFrame.RightVector),
			pistons = table.create(def.Pistons, UP), openUntil = 0, lockedAt = 0, touched = 0, warned = false, inside = {}, bonus = {},
		}
		locks[id] = lock
		publish(lock)
		if Registry.ShopDoors then
			Registry.ShopDoors.SetLocked(id)
		end
	end
	Registry.Remotes.HackKey.OnServerEvent:Connect(Hacker.Answer)
	task.spawn(function()
		while true do
			task.wait(H.Tick)
			local ok, err = pcall(Hacker.Step, clock())
			if not ok then
				warn("[Hacker] erro no laço:", err)
			end
		end
	end)
end

return Hacker
