--[[
	Gangs (servidor): as quadrilhas (Config.Gang; as contas são do Shared/GangRules, que explica a ficha e por que somar nunca perde ponto).
	  Gangs.Init()                     - liga o laço (gravar os pontos, reler os bandos e o placar) e o remote Gangs
	  Gangs.OnLoaded(player)           - o save chegou: lê a ficha do bando e entrega os baús que abriram enquanto a pessoa estava fora
	  Gangs.OnPlayerRemoving(player)   - acerta o save antes da última gravação e manda os pontos que faltam
	  Gangs.Score(player, kind, zone?) - um golpe que não é malote: "Armored", "Jail" (fugiu da cadeia), "Robot" (o Delegado Robô). Devolve os pontos
	  Gangs.Delivered(player, m)       - o malote entregue (Carry): loja, Museu, Banco, invasão e vingança
	  Gangs.Same(a, b)                 - são do mesmo bando? (o Player ou o UserId de quem está no servidor)
	  Gangs.Make(deps)                 - monta o sistema com o DataStore, o relógio e os avisos de fora (o spec do Lune usa falsos)
	Um bando neste servidor é um Book: a última ficha lida e Owed, os totais que ainda faltam gravar. O jogo nunca espera o DataStore: os pontos contam
	na hora na cópia daqui e vão em lotes a cada WriteEvery, na saída da pessoa e no fechamento; falhou, ficam no Owed e tentam de novo.
	As telas leem os atributos Gang (o id) e GangLook (nome, emblema e cor) de cada jogador e, em ReplicatedStorage.Ranking, Gangs (o placar, JSON de
	{ Id, Look, Value }), GangsHere (JSON: id -> os pontos dos bandos daqui, para a linha VOCÊ) e Crown (o id da campeã da semana passada). O resto vai só para quem é do bando, pelo Event: GangState, GangInvite, GangJoined,
	GangChest, GangNear e GangOut.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local MissionRules = require(ReplicatedStorage.Shared.MissionRules)
local Rules = require(ReplicatedStorage.Shared.GangRules)
local ShopBook = require(ReplicatedStorage.Shared.ShopBook)
local Registry = require(script.Parent.Registry)

local C = Config.Gang

local Gangs = {}

export type Deps = {
	Store: (name: string) -> any, -- o DataStore das fichas (pode dar erro)
	Board: (name: string) -> any, -- o OrderedDataStore da semana (pode dar erro)
	Now: () -> number,
	Players: () -> { any },
	Profile: (player: any) -> any?,
	NewId: () -> string,
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Send: (player: any, kind: string, data: any) -> (), -- Event para a tela dela
	Mark: (player: any, id: string?, look: string?) -> (), -- os atributos que todas as telas leem
	Pay: (player: any, amount: number) -> number, -- com o bônus que vale para a máquina dela
	Paid: (player: any, money: number, levels: { number }, leaving: boolean) -> (), -- o dinheiro já está na carteira: salvar, o placar, a tela
	Saved: (player: any) -> (), -- entrou ou saiu de um bando: salvar logo
	Log: (player: any, event: string, value: number) -> (),
	Publish: (name: string, value: any) -> (), -- "Gangs" (as linhas do placar) | "GangsHere" (id -> pontos) | "Crown" (id)
	Wait: (seconds: number) -> (),
	Later: (fn: () -> ()) -> (),
	Warn: (...any) -> (),
}

type Book = {
	Id: string,
	Gang: Rules.Gang?, -- a última ficha lida, já com o que ainda falta gravar
	Gone: boolean, -- o DataStore respondeu que essa ficha não existe
	ReadAt: number, AskedAt: number, -- quando a última leitura boa começou; quando foi a última tentativa
	Owed: { [string]: Rules.By },
	Sure: { [string]: number }, -- semana -> o total já gravado na ficha; Ranked = o que este servidor já pôs no placar
	Ranked: { [string]: number },
	Busy: boolean,
	Near: string, -- o último "faltam 4 pontos" que avisou, para não repetir
}

local CALL_GAP = 0.25 -- entre duas chamadas seguidas de DataStore (s)
local TRIES, TRY_GAP = 3, 2
local BUSY_GAP, BUSY_MAX = 0.2, 12 -- espera a conversa que já está acontecendo com a mesma ficha (s)
local RETRY = 15 -- ficha que não veio: pede de novo depois de tanto (s)
local CROWN_LATE = 900 -- até quando a semana passada ainda pode mudar por gravação atrasada (s)

local function zoneOf(id: any): number?
	local shop = ShopBook.Any(id)
	return shop and shop.Zone
end

function Gangs.Make(deps: Deps)
	local system = {}
	local books: { [string]: Book } = {}
	local acting: { [any]: boolean } = setmetatable({}, { __mode = "k" }) :: any -- um pedido por vez de cada pessoa
	local invites: { [number]: { [number]: { Gang: string, At: number } } } = {}
	local called: { [number]: number } = {} -- quando chegou o último convite de cada pessoa
	local arrived: { [any]: number } = setmetatable({}, { __mode = "k" }) :: any -- quando cada pessoa chegou a este servidor
	local looks: { [string]: string } = {} -- o nome e o emblema de um bando nunca mudam
	local top: { { Id: string, Value: number } } = {}
	local topWeek, topAt = "", -math.huge
	local seenWeek = Rules.Week(deps.Now())
	local crown, crownWeek = "", ""
	local pending = 0

	local function saveOf(player: any): (any, any)
		local profile = deps.Profile(player)
		if not profile or profile.CanSave ~= true or profile.Final == true or type(profile.Data.Gang) ~= "table" then
			return nil, nil
		end
		return profile.Data, profile.Gang or profile.Data.Gang -- profile.Gang: só no ensaio do Studio (o Init explica)
	end

	local function safely(what: string, fn: (...any) -> ...any, ...: any)
		local ok, err = pcall(fn, ...)
		if not ok then
			deps.Warn("[Gangs] " .. what .. " falhou:", err)
		end
	end

	local function later(fn: () -> ())
		pending += 1
		deps.Later(function()
			safely("uma tarefa", fn)
			pending -= 1
		end)
	end

	local function playersOf(id: string): { any }
		local list = {}
		for _, player in deps.Players() do
			local _, mine = saveOf(player)
			if mine and mine.Id == id then
				table.insert(list, player)
			end
		end
		return list
	end

	local function find(userId: any): any?
		for _, player in deps.Players() do
			if player.UserId == userId then
				return player
			end
		end
		return nil
	end

	---------------------------------------------------------------------
	-- A ficha: a cópia daqui e a conversa com o DataStore
	---------------------------------------------------------------------

	local function bookOf(id: string): Book
		local book = books[id]
		if not book then
			book = { Id = id, Gone = false, ReadAt = -math.huge, AskedAt = -math.huge, Owed = {}, Sure = {}, Ranked = {}, Busy = false, Near = "" }
			books[id] = book
		end
		return book
	end

	local function owe(book: Book, week: string, uid: string, total: number)
		local by = book.Owed[week] or {}
		book.Owed[week] = by
		by[uid] = math.max(by[uid] or 0, total)
	end

	local function copy(owed: { [string]: Rules.By }): { [string]: Rules.By }
		local out = {}
		for week, by in owed do
			out[week] = table.clone(by)
		end
		return out
	end

	-- Uma ida ao DataStore por esta ficha: grava o que falta (e o que `change` fizer nela) ou, sem nada a gravar, só lê. `change(ficha)` devolve a ficha
	-- a gravar ou (nil, motivo). Uma conversa de cada vez por bando: a leitura velha que chega depois da gravação nova faria quem acabou de entrar
	-- parecer de fora. O UpdateAsync pode chamar a função várias vezes: ela só mexe na ficha que recebeu.
	local function talk(book: Book, tries: number, change: ((gang: Rules.Gang?) -> (Rules.Gang?, string?))?): (boolean, string?)
		local waited = 0
		while book.Busy do
			if waited >= BUSY_MAX then
				return false, "GANG_BUSY"
			end
			deps.Wait(BUSY_GAP)
			waited += BUSY_GAP
		end
		book.Busy = true
		local done, why = false, "GANG_BUSY" :: string?
		for try = 1, tries do
			local at, sent = deps.Now(), copy(book.Owed)
			book.AskedAt = at
			local seen: Rules.Gang? = nil -- a ficha que está lá, quando nada foi gravado
			local refused: string? = nil
			local wrote = false -- a função desistiu de gravar ou não: o que o UpdateAsync devolve quando ela desiste não prova nada
			local ok, got = pcall(function(): any
				local store = deps.Store(C.Store)
				if not change and next(sent) == nil then
					return store:GetAsync(book.Id)
				end
				return store:UpdateAsync(book.Id, function(old)
					refused, seen = nil, Rules.Clean(old)
					local gang: Rules.Gang? = Rules.Clean(old)
					if old ~= nil and not gang then
						error("ficha que não dá para ler: fica como está")
					end
					if change then
						gang, refused = change(gang)
					end
					if gang then
						Rules.Merge(gang, sent, at)
					end
					wrote = gang ~= nil
					return gang
				end)
			end)
			if ok and got ~= nil and not Rules.Clean(got) then
				ok, got = false, "ficha que não dá para ler: fica como está"
			end
			if ok then
				local gang = Rules.Clean(got) or seen
				book.ReadAt, book.Gone, book.Gang = at, gang == nil, gang
				if gang then
					looks[book.Id] = Rules.Encode(gang.Look)
					book.Sure[gang.Week] = Rules.Of(gang, gang.Week)
					if sent[gang.Last.Week] then
						book.Sure[gang.Last.Week] = Rules.Of(gang, gang.Last.Week)
					end
				end
				for week, by in if wrote or not gang then sent else {} do
					local owed = book.Owed[week]
					for uid, total in by do
						if owed and owed[uid] == total then
							owed[uid] = nil
						end
					end
					if owed and next(owed) == nil then
						book.Owed[week] = nil
					end
				end
				if gang then
					Rules.Merge(gang, book.Owed, deps.Now()) -- o que foi feito durante a viagem
				end
				done, why = refused == nil, refused
				break
			end
			deps.Warn("[Gangs] o DataStore falhou:", got)
			if try < tries then
				deps.Wait(TRY_GAP)
			end
		end
		book.Busy = false
		return done, why
	end

	-- o total do bando no placar da semana: só sobe, então dois servidores gravando fora de ordem não derrubam ninguém
	local function rank(book: Book)
		for week, total in book.Sure do
			if week ~= "" and total > (book.Ranked[week] or 0) then
				local ok, err = pcall(function()
					deps.Board(C.WeekPrefix .. week):UpdateAsync(book.Id, function(old)
						return if (tonumber(old) or 0) >= total then nil else total
					end)
				end)
				deps.Wait(CALL_GAP)
				if not ok then
					deps.Warn("[Gangs] o placar falhou:", err)
					return
				end
				book.Ranked[week] = total
			end
		end
	end

	---------------------------------------------------------------------
	-- O placar da semana
	---------------------------------------------------------------------

	-- o que foi lido, com o que este servidor já sabe a mais dos bandos daqui
	local function board(): { { Id: string, Value: number } }
		local week = Rules.Week(deps.Now())
		local value: { [string]: number } = {}
		for _, row in if topWeek == week then top else {} do
			value[row.Id] = row.Value
		end
		for id, book in books do
			local total = Rules.Of(book.Gang, week)
			if total > 0 then
				value[id] = math.max(value[id] or 0, total)
			end
		end
		local rows = {}
		for id, n in value do
			table.insert(rows, { Id = id, Value = n })
		end
		table.sort(rows, function(a, b)
			return if a.Value ~= b.Value then a.Value > b.Value else a.Id < b.Id
		end)
		return rows
	end

	local function publish()
		local rows = {}
		for _, row in board() do
			if looks[row.Id] and #rows < C.Top then
				table.insert(rows, { Id = row.Id, Look = looks[row.Id], Value = row.Value })
			end
		end
		deps.Publish("Gangs", rows)
		local week, here = Rules.Week(deps.Now()), {}
		for id, book in books do
			here[id] = Rules.Of(book.Gang, week)
		end
		deps.Publish("GangsHere", here)
		deps.Publish("Crown", crown)
	end

	local function page(week: string, size: number): { { Id: string, Value: number } }?
		local ok, got = pcall(function()
			local rows = {}
			for _, item in deps.Board(C.WeekPrefix .. week):GetSortedAsync(false, size, 1):GetCurrentPage() do
				if type(item.key) == "string" and type(item.value) == "number" and item.value > 0 then
					table.insert(rows, { Id = item.key, Value = item.value })
				end
			end
			return rows
		end)
		deps.Wait(CALL_GAP)
		if not ok then
			deps.Warn("[Gangs] ler o placar falhou:", got)
			return nil
		end
		return got :: any
	end

	function system.ReadBoard()
		local now = deps.Now()
		local week, last = Rules.Week(now), Rules.LastWeek(now)
		topAt = now
		local rows = page(week, C.Top)
		if rows then
			for _, row in rows do
				if not looks[row.Id] then -- um bando de outro servidor: o nome dele está na ficha
					local ok, got = pcall(function()
						return Rules.Clean(deps.Store(C.Store):GetAsync(row.Id))
					end)
					looks[row.Id] = if ok and got then Rules.Encode(got.Look) else nil
					deps.Wait(CALL_GAP)
				end
			end
			top, topWeek = rows, week
		end
		if crownWeek ~= last then
			local best = page(last, 1)
			if best then
				crown = if best[1] then best[1].Id else ""
				crownWeek = if now - Rules.WeekStart(now) >= CROWN_LATE then last else ""
			end
		end
		publish()
	end

	---------------------------------------------------------------------
	-- A tela de cada pessoa
	---------------------------------------------------------------------

	function system.State(player: any): any
		local data, mine = saveOf(player)
		if not data then
			return nil
		end
		local now = deps.Now()
		local delivered = tonumber(type(data.Stats) == "table" and data.Stats.Delivered) or 0
		local state: any = { NoInvite = mine.NoInvite == true, Need = math.max(0, C.MinDelivered - delivered), Left = Rules.WeekLeft(now) }
		if mine.Id == "" then
			return state
		end
		state.Id = mine.Id
		local book = bookOf(mine.Id)
		local gang = book.Gang
		if not gang then
			return state -- tem bando, mas a ficha ainda não chegou
		end
		Rules.Merge(gang, {}, now)
		local week = Rules.Week(now)
		local by = Rules.By(gang, week)
		state.Look = Rules.Encode(gang.Look)
		state.Boss = gang.Boss == player.UserId
		state.Points = Rules.Total(by)
		state.Mine = by[tostring(player.UserId)] or 0
		state.Took = if mine.Week == week then mine.Took else 0
		state.Place, state.Short = Rules.Place(board(), gang.Id, state.Points)
		state.Crown = crown ~= "" and crown == gang.Id
		state.Members = {}
		for i, member in gang.Members do
			state.Members[i] = { Id = member.Id, Name = member.Name, Points = by[tostring(member.Id)] or 0, Boss = member.Id == gang.Boss, Here = find(member.Id) ~= nil }
		end
		local income, zone = Formulas.FarmIncome(data.Farm or 1), MissionRules.Zone(data.Weapons)
		state.Worth = {}
		for level in C.Chest do
			state.Worth[level] = deps.Pay(player, Rules.Money(level, income, zone))
		end
		return state
	end

	local function push(player: any)
		safely("a tela", function()
			deps.Send(player, "GangState", system.State(player))
		end)
	end

	local function pushAll(id: string)
		for _, player in playersOf(id) do
			push(player)
		end
	end

	---------------------------------------------------------------------
	-- Acertar a semana de uma pessoa: os baús que ela tem a receber
	---------------------------------------------------------------------

	local function pay(player: any, data: any, levels: { number }, leaving: boolean)
		local income, zone = Formulas.FarmIncome(data.Farm or 1), MissionRules.Zone(data.Weapons)
		local money = 0
		for _, level in levels do
			local base = Rules.Money(level, income, zone)
			local ok, with = pcall(deps.Pay, player, base)
			money += if ok then with else base
		end
		data.Wallet += money -- o Took já subiu e nada esperou no meio: um save leva os dois lados ou nenhum
		local level = levels[#levels]
		safely("o depois do baú", deps.Paid, player, money, levels, leaving)
		if not leaving then
			safely("o baú na tela", deps.Send, player, "GangChest", { Level = level, Count = #levels, Money = money, Next = C.Chest[level + 1] and C.Chest[level + 1].Points })
		end
	end

	-- `force`: a pessoa está saindo (do bando ou do jogo) e não dá para esperar a leitura de depois da virada
	local function settle(player: any, force: boolean?, leaving: boolean?)
		local data, mine = saveOf(player)
		if not data or mine.Id == "" then
			return
		end
		local book, now = bookOf(mine.Id), deps.Now()
		local gang = book.Gang
		if gang then
			Rules.Merge(gang, {}, now)
			if Rules.Heal(mine, player.UserId, gang) then
				owe(book, mine.Week, tostring(player.UserId), mine.Points)
			end
		end
		if not book.Gone and not (force and gang) and not Rules.Ready(mine, gang, now, book.ReadAt) then
			return
		end
		local levels = Rules.Collect(mine, player.UserId, gang, now)
		if #levels > 0 then
			pay(player, data, levels, leaving == true)
		end
		if gang and Rules.Member(gang, player.UserId) then
			deps.Mark(player, gang.Id, Rules.Encode(gang.Look))
			return
		end
		if book.ReadAt < (arrived[player] or -math.huge) then
			return -- a cópia daqui é de antes de ela chegar: ela pode ter entrado no bando em outro servidor. Quem decide é a leitura da chegada
		end
		-- o chefe tirou, ou a ficha não existe mais
		mine.Id, mine.Points = "", 0
		deps.Mark(player, nil, nil)
		if not leaving and not force then
			safely("o aviso", deps.Send, player, "GangOut", { Why = if gang then "GANG_KICKED" else "GANG_OVER" })
			push(player)
			deps.Saved(player)
		end
	end

	-- depois de qualquer novidade da ficha: os baús de todo mundo daqui, o avisinho de quando falta pouco e as telas
	local function news(book: Book)
		for _, player in playersOf(book.Id) do
			safely("acertar", settle, player)
		end
		local week = Rules.Week(deps.Now())
		local goal, left = Rules.Next(Rules.Of(book.Gang, week))
		local near = week .. ":" .. tostring(goal)
		if book.Gang and goal and left <= C.Near and book.Near ~= near then
			book.Near = near
			for _, player in playersOf(book.Id) do
				safely("o avisinho", deps.Send, player, "GangNear", { Left = left })
			end
		end
		pushAll(book.Id)
		publish()
	end

	---------------------------------------------------------------------
	-- Os pontos
	---------------------------------------------------------------------

	function system.Score(player: any, kind: any, zone: any): number
		local points = Rules.Points(kind, zone)
		local _, mine = saveOf(player)
		if points <= 0 or not mine or mine.Id == "" then
			return 0
		end
		local book, now, uid = bookOf(mine.Id), deps.Now(), tostring(player.UserId)
		local week = Rules.Week(now)
		local owed = book.Owed[week]
		local total = math.max(if mine.Week == week then mine.Points else 0, Rules.By(book.Gang, week)[uid] or 0, owed and owed[uid] or 0) + points
		owe(book, week, uid, total)
		if mine.Week == week then
			mine.Points = total
		end -- senão o save ainda é o da semana passada, com um baú por pegar: a ficha guarda estes pontos até lá
		if book.Gang then
			Rules.Merge(book.Gang, book.Owed, now)
			news(book)
		end
		return points
	end

	function system.Delivered(player: any, m: any): number
		local data, mine = saveOf(player)
		if mine and mine.Id == "" then
			local delivered = tonumber(type(data.Stats) == "table" and data.Stats.Delivered) or 0
			if delivered <= C.MinDelivered then
				push(player)
			end
			if delivered == C.MinDelivered then
				safely("o aviso", deps.Send, player, "GangReady", {})
			end
		end
		return system.Score(player, Rules.Kind(m, zoneOf))
	end

	---------------------------------------------------------------------
	-- Montar, chamar, entrar, sair e tirar
	---------------------------------------------------------------------

	-- a gravação deu certo: o save passa a ser deste bando
	local function enter(player: any, book: Book): boolean
		local _, mine = saveOf(player)
		if not mine or mine.Id ~= "" then -- saiu do jogo enquanto gravava: não deixa um lugar ocupado por ninguém
			local uid = player.UserId
			later(function()
				talk(book, TRIES, function(gang)
					if gang then
						Rules.Leave(gang, uid)
					end
					return gang
				end)
			end)
			return false
		end
		Rules.Collect(mine, player.UserId, nil, deps.Now()) -- sem bando: só põe o save na semana de agora
		mine.Id, mine.Points = book.Id, 0
		invites[player.UserId] = nil
		news(book)
		deps.Saved(player)
		return true
	end

	local ACTIONS: { [string]: (player: any, mine: any, ...any) -> (boolean, string?, { [string]: any }?) } = {}

	function ACTIONS.Create(player, mine, a, b, emblem, color)
		local data = saveOf(player)
		local look = Rules.Look(a, b, emblem, color)
		local need = C.MinDelivered - (tonumber(type(data.Stats) == "table" and data.Stats.Delivered) or 0)
		if mine.Id ~= "" then
			return false, "GANG_ALREADY"
		elseif need > 0 then
			return false, if need == 1 then "GANG_NEED_ONE" else "GANG_NEED", { n = need }
		elseif not look then
			return false, nil
		end
		local id, name, now = deps.NewId(), player.DisplayName, deps.Now()
		local book = bookOf(id)
		local ok = talk(book, TRIES, function(gang)
			return gang or Rules.New(id, look, player.UserId, name, now) -- já existe: a tentativa de antes deu erro depois de gravar
		end)
		if not ok or not enter(player, book) then
			return false, "GANG_BUSY"
		end
		safely("o registro", deps.Log, player, C.Event.New, 1)
		return true
	end

	function ACTIONS.Invite(player, mine, userId)
		local gang = mine.Id ~= "" and bookOf(mine.Id).Gang or nil
		local target = find(userId)
		if not gang then
			return false, "GANG_BUSY"
		elseif gang.Boss ~= player.UserId then
			return false, "GANG_NOT_BOSS"
		elseif #gang.Members >= C.Size then
			return false, "GANG_FULL", { n = C.Size }
		elseif not target or target == player then
			return false, "GANG_LEFT_SERVER"
		end
		local _, theirs = saveOf(target)
		local who, now = { name = target.DisplayName }, deps.Now()
		if not theirs then
			return false, "GANG_BUSY"
		elseif theirs.Id ~= "" then
			return false, "GANG_HAS", who
		elseif theirs.NoInvite == true then
			return false, "GANG_NO_INVITE", who
		elseif now - (called[target.UserId] or -math.huge) < C.InviteEvery then
			return false, "GANG_SOON", who
		end
		called[target.UserId] = now
		local mail = invites[target.UserId] or {}
		mail[player.UserId] = { Gang = gang.Id, At = now }
		invites[target.UserId] = mail
		deps.Send(target, "GangInvite", { Id = player.UserId, Name = player.DisplayName, Look = Rules.Encode(gang.Look), Members = #gang.Members, Life = C.InviteLife })
		return true
	end

	-- `from` = quem chamou: com dois convites na mão, a pessoa entra no bando do cartão que ela tocou, nunca no do outro
	function ACTIONS.Answer(player, mine, yes, from)
		local uid = player.UserId
		local mail = invites[uid] or {}
		local invite = if type(from) == "number" then mail[from] else nil
		if invite then
			mail[from] = nil
		end
		if yes ~= true then
			return true
		elseif not invite or deps.Now() - invite.At > C.InviteLife then
			return false, "GANG_OLD"
		elseif mine.Id ~= "" then
			return false, "GANG_ALREADY"
		end
		local book, name = bookOf(invite.Gang), player.DisplayName
		local ok, why = talk(book, TRIES, function(gang)
			if not gang then
				return nil, "GANG_GONE"
			end
			local entered, refusal = Rules.Join(gang, uid, name, deps.Now())
			return if entered then gang else nil, refusal
		end)
		if not ok then
			if why == "GANG_BUSY" then
				mail[from] = invite -- o DataStore não respondeu: o convite continua valendo
			end
			return false, why, { n = C.Size }
		elseif not enter(player, book) then
			return false, "GANG_BUSY"
		end
		safely("o registro", deps.Log, player, C.Event.Join, #(book.Gang :: any).Members)
		local here = {}
		for _, friend in playersOf(book.Id) do
			table.insert(here, friend.UserId)
		end
		for _, friend in playersOf(book.Id) do
			safely("a festa", deps.Send, friend, "GangJoined", { Id = uid, Name = name, Look = looks[book.Id], Here = here })
		end
		return true
	end

	function ACTIONS.Leave(player, mine)
		if mine.Id == "" then
			return true
		end
		local book, uid = bookOf(mine.Id), player.UserId
		settle(player, true)
		if mine.Id == "" then -- já não era: a ficha disse primeiro
			push(player)
			return true
		end
		local before = book.Gang and book.Gang.Boss
		local ok = talk(book, TRIES, function(gang)
			if gang then
				Rules.Leave(gang, uid)
			end
			return gang
		end)
		if not ok then
			return false, "GANG_BUSY"
		end
		local _, now = saveOf(player)
		if now then
			now.Id, now.Points = "", 0
			deps.Mark(player, nil, nil)
			deps.Saved(player)
			push(player)
		end
		news(book)
		local heir = book.Gang and book.Gang.Boss ~= before and find(book.Gang.Boss)
		if heir then
			safely("o aviso", deps.Send, heir, "GangBoss", {})
		end
		return true
	end

	function ACTIONS.Kick(player, mine, userId)
		if mine.Id == "" or type(userId) ~= "number" then
			return false, nil
		end
		local book = bookOf(mine.Id)
		local ok, why = talk(book, TRIES, function(gang)
			if not gang then
				return nil, "GANG_GONE"
			end
			local done, refusal = Rules.Kick(gang, player.UserId, userId)
			if done then
				return gang, nil
			end
			return nil, refusal or "GANG_BUSY"
		end)
		news(book) -- quem foi tirado e está aqui recebe o que tinha a receber, e o aviso
		return ok, why
	end

	function ACTIONS.NoInvite(_player, mine, off)
		mine.NoInvite = off == true
		return true
	end

	-- o remote: (feito, motivo?, argumentos do motivo?, o estado de agora)
	function system.Ask(player: any, action: any, ...: any): (boolean, string?, any, any)
		local act = if type(action) == "string" then ACTIONS[action] else nil
		local _, mine = saveOf(player)
		if not deps.Allow(player) or not mine then
			return false, "GANG_BUSY", nil, nil
		elseif action == "State" then
			return true, nil, nil, system.State(player)
		elseif not act then
			return false, nil, nil, nil
		elseif acting[player] then
			return false, "GANG_BUSY", nil, nil
		end
		acting[player] = true
		local ran, ok, why, args = pcall(act, player, mine, ...)
		acting[player] = nil
		if not ran then
			deps.Warn("[Gangs] " .. action .. " falhou:", ok)
			return false, "GANG_BUSY", nil, nil
		end
		return ok, why, args, system.State(player)
	end

	---------------------------------------------------------------------
	-- Entrar, sair e o laço
	---------------------------------------------------------------------

	local function refresh(book: Book, tries: number)
		if talk(book, tries) then
			news(book)
			rank(book)
		end
	end

	function system.OnLoaded(player: any)
		local _, mine = saveOf(player)
		if not mine then
			return
		end
		arrived[player] = deps.Now()
		push(player)
		if mine.Id ~= "" then
			local book = bookOf(mine.Id)
			later(function()
				refresh(book, 1)
			end)
		end
	end

	-- os pontos que faltam deste bando: quem saiu não tem próxima volta
	local function flush(book: Book)
		if next(book.Owed) ~= nil and talk(book, TRIES) then
			rank(book)
		end
	end

	function system.OnPlayerRemoving(player: any)
		local uid = player.UserId
		invites[uid], called[uid] = nil, nil
		local _, mine = saveOf(player)
		if not mine or mine.Id == "" then
			return
		end
		local book = bookOf(mine.Id)
		settle(player, false, true) -- sem a ficha certa o save fica como está, e o baú espera a próxima entrada
		later(function()
			flush(book)
			pushAll(book.Id)
		end)
	end

	function system.Tick()
		local now = deps.Now()
		local week = Rules.Week(now)
		local here: { [string]: boolean } = {}
		for _, player in deps.Players() do
			local _, mine = saveOf(player)
			if mine and mine.Id ~= "" then
				here[mine.Id] = true
				bookOf(mine.Id)
			end
		end
		for id, book in table.clone(books) do
			local wait = if book.Gang or book.Gone then C.WriteEvery else RETRY
			if not here[id] and next(book.Owed) == nil then
				if not book.Busy then
					books[id] = nil
				end
			elseif not book.Busy and now - book.AskedAt >= wait then
				refresh(book, 1)
				deps.Wait(CALL_GAP)
			elseif week ~= seenWeek then
				news(book) -- a semana virou: as telas recomeçam do zero na hora
			end
		end
		seenWeek = week
		if now - topAt >= C.ReadEvery or (topWeek ~= week and now - topAt >= RETRY) then
			system.ReadBoard()
		end
	end

	-- o servidor está fechando: manda tudo que falta de uma vez
	function system.Close()
		for _, book in table.clone(books) do
			if next(book.Owed) ~= nil then
				later(function()
					flush(book)
				end)
			end
		end
	end

	function system.Pending(): number
		return pending
	end

	function system.Same(a: any, b: any): boolean
		local function idOf(who: any): string?
			local player = if type(who) == "number" then find(who) else who
			if not player then
				return nil
			end
			local _, mine = saveOf(player)
			return if mine and mine.Id ~= "" then mine.Id else nil
		end
		local one = idOf(a)
		return one ~= nil and one == idOf(b)
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local function closed()
	error("o sistema das quadrilhas não ligou")
end

local system: any = nil

-- as três portas para o Roblox que a conferência ao vivo troca (ela nunca usa os DataStores de verdade)
function Gangs.Source(): { any }
	return game:GetService("Players"):GetPlayers()
end

-- nas conferências ao vivo o ranking já usa o fim "_check": o mesmo vale aqui
local function named(name: string): string
	return name .. (if Registry.Ranking then Registry.Ranking.StoreSuffix else "")
end

function Gangs.Open(name: string): any
	return game:GetService("DataStoreService"):GetDataStore(named(name))
end

function Gangs.OpenBoard(name: string): any
	return game:GetService("DataStoreService"):GetOrderedDataStore(named(name))
end

-- os DataStores do Studio: na memória, somem quando o jogo para
local function rehearsal(): (name: string) -> any
	local stores: { [string]: any } = {}
	return function(name)
		local store = stores[name]
		if not store then
			local data: { [string]: any } = {}
			store = {}
			stores[name] = store
			function store:GetAsync(key: string): any
				return data[key]
			end
			function store:UpdateAsync(key: string, change: (any) -> any): any
				local new = change(data[key])
				data[key] = if new == nil then data[key] else new
				return new
			end
			function store:GetSortedAsync(_ascending: boolean, size: number): any
				local rows = {}
				for key, value in data do
					table.insert(rows, { key = key, value = value })
				end
				table.sort(rows, function(a, b)
					return a.value > b.value
				end)
				return {
					GetCurrentPage = function()
						return table.move(rows, 1, size, 1, {})
					end,
				}
			end
		end
		return store
	end
end

-- os ganchos dos outros sistemas: um erro daqui nunca segura a entrega, a briga nem a saída de ninguém
local function hook(name: string, fallback: any): (...any) -> any
	return function(...: any): any
		local ok, got = pcall(if system then system[name] else closed, ...)
		if not ok then
			warn("[Gangs] " .. name .. " falhou:", got)
			return fallback
		end
		return got
	end
end

Gangs.OnLoaded = hook("OnLoaded", nil)
Gangs.OnPlayerRemoving = hook("OnPlayerRemoving", nil)
Gangs.Score = hook("Score", 0)
Gangs.Delivered = hook("Delivered", 0)
Gangs.Same = hook("Same", false)
Gangs.State = hook("State", nil)

function Gangs.Init()
	local HttpService = game:GetService("HttpService")

	local function board(): Instance? -- a pasta que as telas dos painéis já leem
		return ReplicatedStorage:FindFirstChild("Ranking")
	end

	-- No Studio a quadrilha é um ensaio: funciona igual, sem DataStore nenhum. O save que o Studio abre é o de verdade, então o bando que está nele fica
	-- quieto: um DataStore de teste não acharia a ficha, e a pessoa perderia a quadrilha dela só de abrir o jogo no Studio
	local studio = game:GetService("RunService"):IsStudio()
	local played: { [any]: any } = setmetatable({}, { __mode = "k" }) :: any -- save -> o bando do ensaio
	if studio then
		Gangs.Open = rehearsal()
		Gangs.OpenBoard = rehearsal()
		print("[Gangs] (Studio) a quadrilha daqui é um ensaio: não fica guardada nem mexe na de verdade")
	end

	system = Gangs.Make({
		Store = function(name)
			return Gangs.Open(name)
		end,
		Board = function(name)
			return Gangs.OpenBoard(name)
		end,
		Now = os.time,
		Players = function()
			return Gangs.Source()
		end,
		Profile = function(player)
			local profile = Registry.Data.Get(player)
			if not (studio and profile) then
				return profile
			end
			played[profile.Data] = played[profile.Data] or { Id = "", Week = "", Points = 0, Took = 0, NoInvite = false }
			return { CanSave = true, Final = profile.Final, Data = profile.Data, Gang = played[profile.Data] }
		end,
		NewId = function()
			return HttpService:GenerateGUID(false)
		end,
		Allow = function(player)
			return Registry.RateLimit.Allow(player, "Gangs", C.Rate)
		end,
		Send = function(player, kind, data)
			Registry.Remotes.Event:FireClient(player, kind, data)
		end,
		Mark = function(player, id, look)
			player:SetAttribute("Gang", id)
			player:SetAttribute("GangLook", look)
		end,
		Pay = function(player, amount)
			return if Registry.Bonus then Registry.Bonus.Pay(player, "Farm", amount) else amount
		end,
		Paid = function(player, money, levels, leaving)
			if Registry.Ranking then
				Registry.Ranking.Earned(player, money)
			end
			if Registry.Analytics then
				for _, level in levels do
					Registry.Analytics.Log(player, C.Event.Chest, level)
				end
			end
			if not leaving then -- quem está saindo é salvo logo depois deste gancho
				task.spawn(Registry.Data.Save, player)
				if Registry.Economy then
					Registry.Economy.Push(player)
				end
			end
		end,
		Saved = function(player)
			task.spawn(Registry.Data.Save, player)
		end,
		Log = function(player, event, value)
			if Registry.Analytics then
				Registry.Analytics.Log(player, event, value)
			end
		end,
		Publish = function(name, value)
			local folder = board()
			if folder then
				folder:SetAttribute(name, if type(value) == "table" then HttpService:JSONEncode(value) else value)
			end
		end,
		Wait = task.wait,
		Later = task.defer, -- depois dos ganchos de saída dos outros sistemas
		Warn = warn,
	})
	Registry.Remotes.Gangs.OnServerInvoke = function(player: Player, ...: any)
		return system.Ask(player, ...)
	end
	task.spawn(function()
		while true do
			local ok, err = pcall(system.Tick)
			if not ok then
				warn("[Gangs] o laço falhou:", err)
			end
			task.wait(C.Tick)
		end
	end)

	-- o servidor fechando espera as gravações que faltam (por pouco tempo)
	game:BindToClose(function()
		local started = os.clock()
		task.wait()
		system.Close()
		while system.Pending() > 0 and os.clock() - started < 10 do
			task.wait(0.1)
		end
	end)
end

return Gangs
