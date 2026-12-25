--[[
	Hacker: o desafio das travas na vitrine do Lendário das lojas grandes (Config.Hacker; as contas no Shared/HackRules). O item, a rodada e a
	entrega são do Loot; aqui mora a sessão. O toque em HACKEAR cai em Hacker.Begin: um hacker por vitrine, uma trava por acerto.
	- O servidor manda em tudo: sorteia a rodada (Event "HackRound"), recebe cada resposta pelo HackKey, conta o tempo, confere a cada passo a
	  distância, o tonto, o malote na mão e se o item ainda está lá e é desta rodada (vault.Refuse, a mesma conferência de pegar os outros itens).
	- Acertou: a trava estoura e a próxima começa sozinha. Na última o item é entregue uma vez só (vault.Deliver, o mesmo caminho dos outros itens
	  da vitrine) e o alarme toca quando ele sai de lá: Ring s depois, ou na hora em que a pessoa se afasta.
	- Errou ou demorou: a vitrine dá um choque, o alarme da loja toca (Shops.StartAlarm) e a mesma trava recomeça depois de Retry s. As que já
	  estouraram ficam assim; sem ninguém mexendo por ResetAfter s, fecham de novo.
	- Levou uma pancada (o LastHit que o Combat escreve no boneco), foi para longe, ficou tonto, com malote ou saiu do jogo: larga o aparelho, sem
	  alarme, e a vitrine fica livre. As travas que já soltou esperam: despistou o segurança, continua de onde parou.
	Atributos no LootItem (o servidor escreve, a tela lê): HeldBy (quem está hackeando, 0 = ninguém), Locks (quantas travas), Popped (quantas já
	estouraram) e Shock (conta os choques).
	  Hacker.Begin(player, vault)           o toque em HACKEAR
	  Hacker.Answer(player, id, step, a, b) a resposta (nada do que chega é confiável); step "stop" = fechou o aparelho
	  Hacker.Release(player)                larga a vitrine (a fuga e quem sai do jogo). Devolve se largou alguma
	  Hacker.Busy(player)                   está numa vitrine agora? (o laser da Joalheria passa na frente dela: não queima quem está parado ali)
	  Hacker.Step(now)                      um passo do laço
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local HackRules = require(ReplicatedStorage.Shared.HackRules)
local Rng = require(ReplicatedStorage.Shared.Rng)
local Registry = require(script.Parent.Registry)

local Hacker = {}

local H = Config.Hacker

-- a vitrine, como o Loot a entrega
export type Vault = {
	ShopId: string,
	Model: Model,
	Refuse: (Player) -> string?, -- por que esta pessoa não pode pegar o item agora: a chave do aviso, "" = longe, nil = pode
	Round: () -> number, -- a rodada das vitrines deste instante
	Live: () -> boolean, -- o item está lá?
	Deliver: (Player) -> boolean, -- entrega o item (uma vez só)
}
type Ring = { player: Player, at: number, from: Vector3? } -- o alarme da vitrine aberta: a hora, e de onde a pessoa ainda não saiu
type Case = { vault: Vault, level: number, locks: number, popped: number, plan: { string }, index: number, touched: number, run: any, ring: Ring? }
type Run = { player: Player, case: Case, round: HackRules.Round?, id: number, began: number, nextAt: number, lead: number, tried: boolean, hurt: any, clean: boolean? } -- clean = abriu todas as travas, desde a primeira, sem errar

local cases: { [Model]: Case } = {}
local runs: { [Player]: Run } = {}
local seen: { [Player]: { [string]: boolean } } = {} -- os desafios que a pessoa já viu nesta visita: a primeira vez tem dica e mais tempo
local rng: any = nil
local serial = 0 -- o número da rodada: a resposta de uma que já acabou não vale para a seguinte

---------------------------------------------------------------------
-- Ajudantes
---------------------------------------------------------------------

local function clock(): number
	return Workspace:GetServerTimeNow()
end

local function notify(player: Player, key: string, kind: string)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.NotifyPlayer(player, key, nil, kind)
	end
end

local function send(player: Player, kind: string, data: any)
	if player.Parent and Registry.Remotes then
		Registry.Remotes.Event:FireClient(player, kind, data)
	end
end

local function alarm(case: Case)
	if Registry.Shops then
		Registry.Shops.StartAlarm(case.vault.ShopId)
	end
end

local function lastHit(player: Player): any
	local character = player.Character
	return character and character:GetAttribute("LastHit")
end

local function place(player: Player): Vector3?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root.Position else nil
end

local function setPopped(case: Case, count: number)
	case.popped = count
	case.vault.Model:SetAttribute("Popped", count)
end

-- as travas fecham de novo, com desafios novos
local function arm(case: Case, index: number)
	case.index = index
	case.plan = HackRules.Plan(case.locks, rng)
	setPopped(case, 0)
end

---------------------------------------------------------------------
-- A sessão de uma pessoa
---------------------------------------------------------------------

local ENDS = { ROB_KNOCKED = "knocked", ROB_CARRYING = "stop", LOOT_TAKEN = "gone" }
local NOTES = { away = "HACK_AWAY", gone = "HACK_GONE", hit = "HACK_HURT" }

local function finish(r: Run, reason: string)
	if runs[r.player] ~= r then
		return
	end
	runs[r.player] = nil -- primeiro: outra resposta no mesmo instante não encontra nada
	r.round = nil
	local case = r.case
	case.run, case.touched = nil, clock()
	case.vault.Model:SetAttribute("HeldBy", 0)
	send(r.player, "HackEnd", { reason = reason, shop = case.vault.ShopId })
	if NOTES[reason] then
		notify(r.player, NOTES[reason], "bad")
	end
end

local function begin(r: Run, now: number)
	local case, player = r.case, r.player
	local lock = case.popped + 1
	local kind = case.plan[lock]
	local known = seen[player]
	if not known then
		known = {}
		seen[player] = known
	end
	local first = not known[kind]
	known[kind] = true
	serial += 1
	r.id, r.tried = serial, false
	local round = HackRules.New(kind, case.level + lock - 1, rng, now, r.lead, if first then H.First else 0)
	r.round, r.lead = round, H.Lead
	local view = HackRules.View(round)
	view.id, view.shop, view.lock, view.locks, view.first = r.id, case.vault.ShopId, lock, case.locks, first
	send(player, "HackRound", view)
end

local function win(r: Run, now: number)
	local case = r.case
	r.round = nil
	setPopped(case, case.popped + 1)
	send(r.player, "HackDown", { id = r.id, lock = case.popped, locks = case.locks })
	if case.popped < case.locks then
		r.nextAt = now + H.Pause
		return
	end
	case.ring = { player = r.player, at = now + H.Ring, from = place(r.player) }
	local got = case.vault.Deliver(r.player)
	if got and r.clean and Registry.Cards then -- a conta do desenho Raio
		Registry.Cards.Count(r.player, "Hacker")
	end
	finish(r, if got then "open" else "gone")
end

local function lose(r: Run, reason: string, now: number)
	local model = r.case.vault.Model
	r.clean = false
	r.round, r.nextAt = nil, now + H.Retry
	model:SetAttribute("Shock", (model:GetAttribute("Shock") or 0) + 1)
	alarm(r.case)
	send(r.player, "HackFail", { id = r.id, reason = reason, retry = if r.tried then r.nextAt else 0 })
	if not r.tried then
		finish(r, "idle") -- nem encostou na tela: não fica dando choque sozinha
	end
end

---------------------------------------------------------------------
-- O que chega da pessoa
---------------------------------------------------------------------

function Hacker.Begin(player: Player, vault: Vault)
	local case = cases[vault.Model]
	if not case or runs[player] then
		return
	end
	if Registry.RateLimit and not Registry.RateLimit.Allow(player, "HackBegin", Config.Robbery.RateLimit) then
		return
	end
	local why = vault.Refuse(player)
	if why then
		if why ~= "" then
			notify(player, why, "bad")
		end
		return
	end
	if case.run then
		notify(player, "HACK_BUSY", "info")
		return
	end
	local now = clock()
	local index = vault.Round()
	if index ~= case.index or case.popped >= case.locks then
		arm(case, index)
	end
	if Registry.Escape then
		Registry.Escape.Reveal(player) -- roubar acaba com o sumiço da fumaça
	end
	local r: Run = { player = player, case = case, round = nil, id = 0, began = now, nextAt = now, lead = H.Plug, tried = false, hurt = lastHit(player), clean = case.popped == 0 }
	runs[player], case.run = r, r
	vault.Model:SetAttribute("HeldBy", player.UserId)
	begin(r, now)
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
	if not round or id ~= r.id or r.case.vault.Refuse(player) then
		return -- o laço fecha a sessão de quem já não pode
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

function Hacker.Release(player: Player): boolean
	local r = runs[player]
	if r then
		finish(r, "stop")
	end
	return r ~= nil
end

function Hacker.Busy(player: Player): boolean
	if runs[player] then
		return true
	end
	for _, case in cases do
		if case.ring and case.ring.player == player then
			return true
		end
	end
	return false
end

function Hacker.OnPlayerRemoving(player: Player)
	Hacker.Release(player)
	seen[player] = nil
end

---------------------------------------------------------------------
-- O laço
---------------------------------------------------------------------

local function stepRun(r: Run, now: number)
	local case = r.case
	local why = case.vault.Refuse(r.player)
	if why then
		finish(r, ENDS[why] or "away")
	elseif lastHit(r.player) ~= r.hurt then
		finish(r, "hit")
	elseif case.vault.Round() ~= case.index then
		finish(r, "gone") -- a loja trocou a vitrine
	elseif now - r.began > H.Session then
		finish(r, "idle")
	elseif r.round then
		if HackRules.Late(r.round, now) then
			r.round.Done = true
			lose(r, "late", now)
		end
	elseif now >= r.nextAt then
		begin(r, now)
	end
end

-- a vitrine aberta: o alarme de todo roubo, quando o item sai de lá
local function stepRing(case: Case, ring: Ring, now: number)
	local at = place(ring.player)
	if now >= ring.at or not at or not ring.from or (at - ring.from).Magnitude > H.Near then
		case.ring = nil
		alarm(case)
	end
end

-- sem ninguém mexendo, as travas fecham de novo: na rodada nova, quando o item voltou (a polícia recuperou) ou depois de um tempo
local function stepCase(case: Case, now: number)
	local index = case.vault.Round()
	local idle = case.popped >= case.locks or now - case.touched > H.ResetAfter
	if index ~= case.index or (case.popped > 0 and idle and case.vault.Live()) then
		arm(case, index)
	end
end

function Hacker.Step(now: number)
	for _, r in runs do
		stepRun(r, now)
	end
	for _, case in cases do
		if case.ring then
			stepRing(case, case.ring, now)
		end
		if not case.run then
			stepCase(case, now)
		end
	end
end

---------------------------------------------------------------------
-- Montagem
---------------------------------------------------------------------

function Hacker.Init()
	rng = Rng.new(math.floor(os.clock() * 1e6) + os.time())
	for _, vault in Registry.Loot.Vaults() do
		local def = H.Shops[vault.ShopId]
		local case: Case = { vault = vault, level = def.Level, locks = def.Locks, popped = 0, plan = {}, index = 0, touched = 0, run = nil }
		cases[vault.Model] = case
		vault.Model:SetAttribute("Locks", def.Locks)
		vault.Model:SetAttribute("Shock", 0)
		arm(case, vault.Round())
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
