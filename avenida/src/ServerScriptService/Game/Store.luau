--[[
	Store (servidor): a loja de Robux. Quem cobra é o Roblox; daqui sai só o que foi comprado (o que é cada coisa: Config.Store).
	  • passes: o servidor pergunta ao Roblox na entrada e logo depois da compra. O aviso de compra sozinho não vale nada, e a posse nunca vai
	    para o save: reembolso, compra pelo site e o teste grátis do Roblox funcionam sem mexer aqui. Só o turbo que vem no kit é para sempre:
	    ele exige a compra de verdade (o campo Owned), e entra uma vez na vida;
	  • o VIP de presente (o dono do jogo dá: Game/Admin) soma ao comprado e não vai para o save. Tirar o presente nunca tira o de quem comprou;
	  • produtos (Festa 2x, Turbo, as malas de dinheiro e os presentes): o recibo e o que foi comprado entram JUNTOS no save, e a compra só é confirmada depois de gravada. O
	    Roblox pergunta de novo até ouvir o sim: o mesmo recibo nunca dá duas vezes, e uma festa paga que não aconteceu (o servidor caiu, a
	    pessoa saiu com ela na fila) acontece na próxima entrada. Uma festa por vez no servidor;
	  • as malas de dinheiro (Minutes): o valor é contado aqui, na hora de entregar, e nunca é menos do que a cartela mostrava. Entra na carteira e só: não é
	    roubo entregue, então não conta para a coroa, os ladrões da semana, as missões nem o álbum;
	  • dar de presente: cada item tem um produto só para isso (GiftOf), e quem o passa de um save para o outro é o Game/StoreGifts. Passe ganho de presente
	    vale como o comprado, para sempre, e esse sim fica no save (data.Store.Got), porque o Roblox não sabe dele;
	  • o dinheiro em dobro (passes e festa) são contas do Game/Bonus; o turbo é o SpeedTimes, que o Economy põe na velocidade de quem está sem
	    o malote (com ele, a velocidade e a checagem de teleporte são as de sempre, e o relógio do turbo para);
	  • servidor privado: compra-se na página do jogo (a tela só mostra onde);
	  • o que a pessoa escolhe (estilo do skate, roupa, rastro, dança, pose, "não mostrar mais ofertas hoje"), pedido no remoto Store.
	Item com ID 0 (Config.Store.Items) não é vendido nem perguntado.
	  Store.Make(deps)            - a conta toda, com o mundo de fora em deps (o store_spec testa com um mundo falso)
	  Store.State(player)         - o StoreRules.State para o State
	  Store.Has(player, key)      - tem? (comprado, de graça ou vindo dentro de outro)
	  Store.Train(player)         - quantas vezes a esteira enche para ele
	  Store.SpeedTimes(player)    - quantas vezes ele corre sem o malote (o turbo)
	  Store.StyleOf(player)       - o estilo do skate que aparece agora
	  Store.Win(player, key)      - ganhou um prêmio do jogo (Kind "Prize"; o save já diz que é dele): sai vestindo, se não está com outra fantasia
	  Store.Gift(player, key, on, now) - o dono do jogo deu (ou tirou) um passe de presente; now = agora mesmo, com a pessoa aqui
	  Store.Whose(player, key)    - "Paid" (comprou, ou ganhou de alguém que comprou), "Given" (é presente do dono do jogo) ou nil
	  Store.OnLoaded(player) / Store.OnReady(player) (já nasceu) / Store.OnPlayerRemoving(player)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Rules = require(ReplicatedStorage.Shared.StoreRules)
local Registry = require(script.Parent.Registry)
local StoreGifts = require(script.Parent.StoreGifts)

local Store = { Warn = warn :: (...any) -> () } -- o teste troca o aviso para conferir que ele saiu

export type Deps = {
	Cfg: any,
	Now: () -> number,
	PlayerById: (id: number) -> any?,
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Save: (player: any) -> boolean, -- grava agora e espera; true só se gravou
	Owns: (player: any, passId: number) -> boolean, -- pergunta ao Roblox (pode dar erro)
	Bought: (player: any, passId: number) -> boolean, -- comprou mesmo? (no teste grátis o Owns diz sim e este diz não)
	Prompt: (player: any, kind: string, id: number) -> (), -- abre a janela de compra do Roblox
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Changed: (player: any) -> (), -- manda o State
	Granted: (player: any, key: string, bought: boolean, now: boolean?) -> (), -- o passe passou a valer (bought = acabou de comprar; now = acabou de ganhar de presente)
	Taken: ((player: any, key: string) -> ())?, -- o presente acabou, e a pessoa não tinha comprado
	Party: (player: any, seconds: number) -> (), -- a festa começou: na tela e no dinheiro de todo mundo
	PartyOver: () -> (),
	Notify: (player: any, key: string, args: any?) -> (),
	Pose: (player: any) -> boolean, -- faz a pose para todos; false = agora não dá
	Dance: (player: any, id: string) -> boolean, -- a mesma coisa com uma dança
	Dress: (player: any) -> (), -- veste no boneco a roupa e o rastro escolhidos
	Restyle: (player: any, style: string) -> (), -- troca o skate que já está nos pés
	Free: (player: any) -> boolean, -- no mundo e sem o malote: só assim o relógio do turbo anda
	Speed: (player: any, left: number) -> (), -- o turbo começou, andou um segundo ou acabou
	Day: () -> number, -- o dia de hoje (para o "não mostrar mais hoje")
	Later: (seconds: number, fn: () -> ()) -> (),
	Wait: (seconds: number) -> (),
	Time: () -> number, -- segundos Unix
	Players: () -> { any }, -- quem está no servidor
	Peek: (userId: number) -> (boolean, any), -- o save de quem não está aqui, só para olhar: (conseguiu ler?, os dados)
	Cash: (player: any, amount: number, mine: boolean) -> (), -- o dinheiro entrou na carteira: a chuva de notas (mine = foi ele que comprou)
	Gave: (player: any, from: any, key: string, amount: number?) -> (), -- a cena de quem recebeu um presente
}
-- owned = tudo o que vale; paid = o que o Roblox confirmou (ou um prêmio do jogo); gift = o que o dono do jogo deu; got = o que outra pessoa deu, com Robux.
-- asked = o Roblox já respondeu sobre os passes dele; giving = o presente que ele está pagando agora
export type Seat = {
	owned: { [string]: boolean }, paid: { [string]: boolean }, gift: { [string]: boolean }, got: { [string]: boolean }, posedAt: number?, dancedAt: number?, seenAt: number?,
	ready: boolean?, asked: boolean?, gone: boolean, giving: StoreGifts.Giving?,
}

-- um erro num aviso ou num enfeite nunca desfaz uma compra
local function try(what: string, fn: (...any) -> ...any, ...: any): (boolean, any)
	local ok, result = pcall(fn, ...)
	if not ok then
		Store.Warn("[Store] " .. what .. " falhou:", result)
	end
	return ok, result
end

function Store.Make(deps: Deps)
	local system = {}
	local cfg = deps.Cfg
	local seats: { [any]: Seat } = {}
	local unsaved: { [string]: boolean } = {} -- recibos que estão na memória mas ainda não foram gravados
	local paidCash: { [string]: number } = {} -- quanto cada um deles pagou em dinheiro do jogo: para o aviso
	local queue: { any } = {}
	local running = false
	local partying = false -- a festa está valendo (o respiro entre duas não conta)

	local function seatOf(player: any): Seat
		local seat = seats[player]
		if not seat then
			seat = { owned = {}, paid = {}, gift = {}, got = {}, gone = false }
			seats[player] = seat
		end
		return seat
	end

	-- o perfil, se dá para gravar nele agora
	local function writable(player: any): any?
		local profile = deps.Profile(player)
		return if profile and profile.CanSave == true and profile.Final ~= true then profile else nil
	end

	---------------------------------------------------------------------
	-- Os passes
	---------------------------------------------------------------------
	function system.Has(player: any, key: string): boolean
		local seat = seats[player]
		return seat ~= nil and Rules.Owns(cfg, seat.owned, key)
	end

	-- quantas vezes os passes dele valem ("Rob" | "Farm" | "Train")
	function system.Times(player: any, what: string): number
		local seat = seats[player]
		return if seat then Rules.Times(cfg, seat.owned, what) else 1
	end

	-- e a festa, para quem já está no jogo (o cofre de quem ficou fora não ganha com a festa que está rolando na chegada)
	function system.PartyTimes(player: any, what: string): number
		local seat = seats[player]
		return if partying and seat and seat.ready then cfg.Items.Party[what] or 1 else 1
	end

	-- o turbo que resta, em segundos
	local function turbo(player: any): number
		local profile = deps.Profile(player)
		return if profile then Rules.Turbo(profile.Data) else 0
	end

	function system.SpeedTimes(player: any): number
		return if turbo(player) > 0 then cfg.Items.Turbo.Speed else 1
	end

	function system.StyleOf(player: any): string
		local profile = deps.Profile(player)
		local store = profile and profile.Data.Store
		return Rules.Style(cfg, system.Has(player, "Skate"), if type(store) == "table" then store.Style else nil)
	end

	-- o turbo que vem no kit: para sempre no save, então só com a compra de verdade
	local function kitTurbo(player: any, attempt: number)
		local profile = writable(player)
		if not profile or seatOf(player).gone then
			return
		end
		local ok, bought = pcall(deps.Bought, player, cfg.Items.Kit.Id)
		if not ok and attempt < cfg.CheckTries then
			deps.Later(cfg.CheckWait, function()
				kitTurbo(player, attempt + 1)
			end)
		elseif ok and bought == true and Rules.KitTurbo(cfg, profile.Data) then
			try("o save", deps.Save, player)
			try("o turbo", deps.Speed, player, Rules.Turbo(profile.Data))
			try("o State", deps.Changed, player)
		end
	end

	-- passou a valer: comprado, prêmio ou presente (o que já valia continua igual)
	local function own(player: any, key: string, bought: boolean, now: boolean?)
		local seat = seatOf(player)
		if seat.owned[key] then
			return
		end
		seat.owned[key] = true
		local item, profile = cfg.Items[key], deps.Profile(player)
		if bought and profile then -- acabou de comprar uma roupa ou um rastro: já sai usando
			for _, id in item.Gives or { key } do
				local kind = cfg.Items[id].Type
				if kind == "Outfit" or kind == "Trail" then
					Rules.Wear(cfg, seat.owned, profile.Data, kind, id)
				end
			end
		end
		try("o passe " .. key, deps.Granted, player, key, bought, now)
		try("a roupa", deps.Dress, player)
		try("o State", deps.Changed, player)
		if key == "Kit" then
			kitTurbo(player, 1)
		end
	end

	local function grant(player: any, key: string, bought: boolean)
		seatOf(player).paid[key] = true
		own(player, key, bought)
	end

	function system.Win(player: any, key: any)
		local it, profile = if type(key) == "string" then cfg.Items[key] else nil, deps.Profile(player)
		if not it or it.Kind ~= "Prize" or not profile then
			return
		end
		if not Rules.Worn(cfg, seatOf(player).owned, profile.Data, it.Type) then
			Rules.Wear(cfg, { [key] = true }, profile.Data, it.Type, key)
		end
		grant(player, key, false)
	end

	-- pergunta ao Roblox. Com erro (ou, logo depois da compra, ainda sem o passe), tenta de novo algumas vezes
	local function check(player: any, seat: Seat, key: string, bought: boolean, attempt: number)
		if seat.gone or seat.paid[key] then
			return
		end
		local ok, owns = pcall(deps.Owns, player, cfg.Items[key].Id)
		if seat.gone then
			return -- saiu enquanto o Roblox respondia
		end
		if ok and owns == true then
			grant(player, key, bought)
		elseif (not ok or bought) and attempt < cfg.CheckTries then
			deps.Later(cfg.CheckWait, function()
				check(player, seat, key, bought, attempt + 1)
			end)
		end
	end

	function system.Whose(player: any, key: string): string?
		local seat = seats[player]
		return if not seat then nil elseif seat.paid[key] or seat.got[key] then "Paid" elseif seat.gift[key] then "Given" else nil
	end

	-- o presente do dono do jogo. Quem comprou nunca perde: antes de tirar, pergunta de novo ao Roblox (e, se ele não respondeu, continua perguntando)
	function system.Gift(player: any, key: any, on: boolean, now: boolean?): boolean
		local it = if type(key) == "string" then cfg.Items[key] else nil
		if not it or it.Kind ~= "Pass" or not deps.Profile(player) then
			return false
		end
		local seat = seatOf(player)
		if on then
			seat.gift[key] = true
			own(player, key, false, now)
			return true
		elseif not seat.gift[key] then
			return false
		end
		seat.gift[key] = nil
		check(player, seat, key, false, 1)
		if not seat.paid[key] and not seat.got[key] and not seat.gift[key] and not seat.gone then
			seat.owned[key] = nil
			if deps.Taken then
				try("tirar o presente", deps.Taken, player, key)
			end
			try("a roupa", deps.Dress, player)
			try("o State", deps.Changed, player)
		end
		return true
	end

	-- a janela de compra de um passe fechou
	function system.OnPass(player: any, passId: any, bought: any)
		local key = Rules.ById(cfg, "Pass", passId)
		if key and bought == true and deps.Profile(player) then
			check(player, seatOf(player), key, true, 1)
		end
	end

	---------------------------------------------------------------------
	-- Os produtos: a festa e o turbo
	---------------------------------------------------------------------
	local function nextParty()
		running = false
		while #queue > 0 do
			local player = table.remove(queue, 1)
			local profile = writable(player)
			if profile and Rules.TakeParty(profile.Data) then
				local seconds = cfg.Items.Party.Seconds
				running, partying = true, true
				try("a festa", deps.Party, player, seconds)
				deps.Later(seconds, function()
					partying = false
					try("o fim da festa", deps.PartyOver)
				end)
				deps.Later(seconds + cfg.Items.Party.Gap, nextParty)
				return
			end
		end
	end

	local function enqueue(player: any)
		table.insert(queue, player)
		if running then
			try("o aviso da fila", deps.Notify, player, "PARTY_WAIT")
		else
			nextParty()
		end
	end

	local gifts = StoreGifts.Make({ Cfg = cfg, Deps = deps, Seat = seatOf, Writable = writable, Own = own, Try = try })

	-- as malas de dinheiro: a conta depende dos passes dele. Quem acabou de entrar espera o Roblox responder (o recibo costuma vir junto com a entrada)
	local function settled(player: any): any?
		local seat = seatOf(player)
		for _ = 1, cfg.CheckTries * cfg.CheckWait do
			if seat.asked or seat.gone then
				break
			end
			deps.Wait(1)
		end
		return writable(player)
	end

	-- o recibo de um produto: true = entregue (o Roblox fica com o Robux e não pergunta mais); false = pergunte de novo depois
	function system.Receipt(info: any): boolean
		local purchase = type(info) == "table" and info.PurchaseId
		local key = type(info) == "table" and Rules.ById(cfg, "Product", info.ProductId)
		if type(purchase) ~= "string" or purchase == "" or not key then
			return false
		end
		local player = deps.PlayerById(info.PlayerId)
		local it = cfg.Items[key]
		local profile = player and (if it.Minutes then settled(player) else writable(player))
		if not profile then
			return false
		end
		if Rules.HasReceipt(profile.Data, purchase) then
			if not unsaved[purchase] then
				return true -- já estava gravado: só faltava o Roblox ouvir
			end
		else
			unsaved[purchase] = true
			local more: { [string]: any }? = nil
			if it.GiftOf then
				more = gifts.Aim(player, it.GiftOf)
			elseif it.Minutes then -- o que a máquina rende agora ou, se for mais, o que a cartela mostrava
				more = { Amount = math.max(Rules.Cash(cfg, seatOf(player).owned, profile.Data, key), Rules.Seen(profile.Data, key)) }
				paidCash[purchase] = more.Amount
			end
			Rules.Add(cfg, profile.Data, key, purchase, more)
		end
		if not deps.Save(player) then
			return false -- fica no save da memória; a próxima pergunta grava e confirma
		end
		if unsaved[purchase] then -- duas perguntas juntas: só uma entrega
			unsaved[purchase] = nil
			if key == "Party" then
				enqueue(player)
			elseif it.GiftOf then
				gifts.Send(player, purchase, profile.Data)
			elseif it.Minutes then
				try("o State", deps.Changed, player)
				if paidCash[purchase] then
					try("a chuva de notas", deps.Cash, player, paidCash[purchase], true)
					paidCash[purchase] = nil
				end
			else
				try("o turbo", deps.Speed, player, Rules.Turbo(profile.Data))
				try("o aviso", deps.Notify, player, "TURBO_ON", { min = math.ceil(Rules.Turbo(profile.Data) / 60) })
				try("o State", deps.Changed, player)
			end
		end
		return true
	end

	-- o relógio do turbo: anda só com a pessoa no mundo e sem o malote
	function system.Step(seconds: number)
		for player, seat in seats do
			local profile = deps.Profile(player)
			if profile and not seat.gone and Rules.Turbo(profile.Data) > 0 and deps.Free(player) then
				local left = Rules.SpendTurbo(profile.Data, seconds)
				try("o turbo", deps.Speed, player, left)
				if left <= 0 then
					try("o aviso", deps.Notify, player, "TURBO_OFF")
					try("o State", deps.Changed, player)
				end
			end
		end
	end

	---------------------------------------------------------------------
	-- Os pedidos da tela
	---------------------------------------------------------------------
	-- o valor que a cartela mostra agora fica no save: se o servidor cair no meio da compra, a pessoa recebe pelo menos ele
	local function promise(player: any, data: any, key: string)
		local seat, amount = seatOf(player), Rules.Cash(cfg, seatOf(player).owned, data, key)
		if Rules.Seen(data, key) == amount then
			return
		end
		Rules.SetSeen(data, key, amount)
		if not seat.seenAt or deps.Now() - seat.seenAt >= 10 then -- (abrir e fechar a compra sem parar não vira uma gravação atrás da outra)
			seat.seenAt = deps.Now()
			deps.Later(0, function()
				try("o save", deps.Save, player) -- em segundo plano: a compra do Roblox abre já
			end)
		end
	end

	local function buy(player: any, key: any): (boolean, string?)
		local it = cfg.Items[key]
		if not it or it.Kind == "Page" or not Rules.ForSale(cfg, key) then
			return false, "STORE_SOON"
		end
		if it.Kind == "Pass" then
			if Rules.Useless(cfg, seatOf(player).owned, key) then
				return false, "STORE_OWNED" -- já tem tudo o que vem nele: ninguém paga duas vezes
			end
			local ok, owns = pcall(deps.Owns, player, it.Id)
			if ok and owns == true then
				grant(player, key, true) -- comprou pelo site: vale sem cobrar de novo
				return false, "STORE_OWNED"
			elseif Rules.Low(cfg, seatOf(player).owned, key) then
				return false, "STORE_STEP" -- a loja mostra um degrau por vez: primeiro o 2x
			end
		else
			local profile = writable(player)
			if not profile or it.GiftOf then
				return false, "STORE_FAILED" -- sem poder gravar o recibo, nem começa a venda (e presente se pede com "Gift", dizendo para quem)
			elseif key == "Turbo" and Rules.Full(cfg, profile.Data) then
				return false, "TURBO_FULL" -- não caberia: ninguém paga por nada
			elseif it.Minutes then
				promise(player, profile.Data, key)
			end
		end
		deps.Prompt(player, it.Kind, it.Id)
		return true, nil
	end

	local function style(player: any, id: any): (boolean, string?)
		if not system.Has(player, "Skate") then
			return false, "STORE_NOT_YOURS"
		end
		local profile = deps.Profile(player)
		if not profile or type(id) ~= "string" or not cfg.Skates.Styles[id] then
			return false, "STORE_FAILED"
		end
		if type(profile.Data.Store) ~= "table" then
			profile.Data.Store = {}
		end
		profile.Data.Store.Style = id
		try("o skate", deps.Restyle, player, id)
		try("o State", deps.Changed, player)
		return true, nil
	end

	local function pose(player: any): (boolean, string?)
		if not system.Has(player, "Vip") then
			return false, "STORE_NOT_YOURS"
		end
		local seat = seatOf(player)
		if seat.posedAt and deps.Now() - seat.posedAt < cfg.Vip.PoseEvery then
			return false, "VIP_POSE_WAIT"
		end
		if not deps.Pose(player) then
			return false, "VIP_POSE_NOT_NOW"
		end
		seat.posedAt = deps.Now()
		return true, nil
	end

	-- uma dança para todos verem: a dele, com o corpo livre (o mesmo que a pose pede)
	local function dance(player: any, id: any): (boolean, string?)
		local it = if type(id) == "string" then cfg.Items[id] else nil
		if not it or it.Type ~= "Dance" or not system.Has(player, id) then
			return false, "STORE_NOT_YOURS"
		end
		local seat = seatOf(player)
		if seat.dancedAt and deps.Now() - seat.dancedAt < cfg.Wheel.Every then
			return false, nil
		end
		if not deps.Dance(player, id) then
			return false, "DANCE_NOT_NOW"
		end
		seat.dancedAt = deps.Now()
		return true, nil
	end

	-- veste a roupa ou o rastro; o que já está usando sai
	local function wear(player: any, id: any): (boolean, string?)
		local it = if type(id) == "string" then cfg.Items[id] else nil
		local profile = deps.Profile(player)
		if not it or not profile or (it.Type ~= "Outfit" and it.Type ~= "Trail") then
			return false, nil
		end
		local owned = seatOf(player).owned
		local now = Rules.Worn(cfg, owned, profile.Data, it.Type)
		if not Rules.Wear(cfg, owned, profile.Data, it.Type, if now == id then nil else id) then
			return false, "STORE_NOT_YOURS"
		end
		try("a roupa", deps.Dress, player)
		try("o State", deps.Changed, player)
		return true, nil
	end

	local function quiet(player: any): (boolean, string?)
		local profile = deps.Profile(player)
		if not profile then
			return false, nil
		end
		Rules.SetQuiet(profile.Data, deps.Day())
		try("o State", deps.Changed, player)
		return true, nil
	end

	local actions: { [string]: (any, any, any) -> (boolean, string?, any?) } = {
		Buy = buy, Style = style, Pose = pose, Dance = dance, Wear = wear, Quiet = quiet, Who = gifts.Who, Gift = gifts.Ask, Hand = gifts.Hand,
	}

	function system.Request(player: any, action: any, id: any, to: any): (boolean, string?, any?)
		local run = if type(action) == "string" then actions[action] else nil
		if not run or not deps.Allow(player) then
			return false, nil
		end
		return run(player, id, to)
	end

	-- a janela de compra de um produto fechou. Comprou: quem entrega é o recibo; desistiu: o valor prometido e o lugar de quem ia receber ficam livres
	function system.OnProduct(player: any, productId: any, bought: any)
		local key = Rules.ById(cfg, "Product", productId)
		local profile = key and deps.Profile(player)
		if not key or not profile then
			return
		elseif cfg.Items[key].GiftOf then
			gifts.Closed(player, cfg.Items[key].GiftOf, bought == true)
		elseif cfg.Items[key].Minutes and bought ~= true then
			Rules.SetSeen(profile.Data, key, nil)
		end
	end

	---------------------------------------------------------------------
	-- Entrada e saída
	---------------------------------------------------------------------
	function system.State(player: any): any
		local profile = deps.Profile(player)
		return if profile then Rules.State(cfg, seatOf(player).owned, profile.Data, deps.Day()) else nil
	end

	function system.OnLoaded(player: any)
		local profile = deps.Profile(player)
		for _, key in if profile then Rules.Prizes(cfg, profile.Data) else {} do
			grant(player, key, false)
		end
		for _, key in if profile then Rules.Got(cfg, profile.Data) else {} do -- o que alguém já deu para ele
			seatOf(player).got[key] = true
			own(player, key, false)
		end
		local seat = seatOf(player)
		for _, key in Rules.Passes(cfg) do
			check(player, seat, key, false, 1)
		end
		seat.asked = true
	end

	-- já nasceu (fora da tela de título): vale a festa que está rolando, e saem as pagas que não chegaram a acontecer
	function system.OnReady(player: any)
		seatOf(player).ready = true
		local left = turbo(player)
		if left > 0 then
			try("o turbo", deps.Speed, player, left)
		end
		local profile = writable(player)
		for _ = 1, if profile then Rules.Owed(profile.Data) else 0 do
			enqueue(player)
		end
		if profile then
			gifts.Resume(player)
		end
	end

	function system.Remove(player: any)
		seatOf(player).gone = true
		seats[player] = nil
		for i = #queue, 1, -1 do
			if queue[i] == player then
				table.remove(queue, i) -- a festa dele continua no save (Owed)
			end
		end
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local system: any = nil
local C = Config.Store
local Players: any, Workspace: any, Costume: any, NameTag: any = nil, nil, nil, nil -- o Init põe (o store_spec carrega este módulo fora do Roblox)

function Store.State(player: Player): any
	return if system then system.State(player) else nil
end

function Store.Has(player: Player, key: string): boolean
	return system ~= nil and system.Has(player, key)
end

function Store.Win(player: Player, key: string)
	if system then
		system.Win(player, key)
	end
end

function Store.Gift(player: Player, key: string, on: boolean, now: boolean?): boolean
	return system ~= nil and system.Gift(player, key, on, now)
end

function Store.Whose(player: Player, key: string): string?
	return if system then system.Whose(player, key) else nil
end

function Store.Train(player: Player): number
	return if system then system.Times(player, "Train") else 1
end

function Store.SpeedTimes(player: Player): number
	return if system then system.SpeedTimes(player) else 1
end

function Store.StyleOf(player: Player): string
	return if system then system.StyleOf(player) else C.Skates.Order[1]
end

-- o cofre que encheu com a pessoa fora foi contado antes de o Roblox confirmar o passe: agora entra a diferença. A festa que estiver rolando não conta
local topping = false
local function topUp(player: Player)
	topping = true
	local ok, err = pcall(Registry.Economy.TopUp, player)
	topping = false
	if not ok then
		warn("[Store] a diferença do cofre falhou:", err)
	end
end

local function granted(player: Player, key: string, bought: boolean, now: boolean?)
	local item = C.Items[key]
	if key == "Vip" then
		player:SetAttribute("Vip", true) -- as telas: o nome dourado no bate-papo e na placa da base, e o botão da pose
		task.spawn(NameTag.Paint, player)
	elseif key == "Skate" and Registry.Escape and Registry.Escape.Restyle then
		Registry.Escape.Restyle(player, Store.StyleOf(player))
	end
	if item.Farm and not bought and not now then
		topUp(player) -- quem comprou (ou ganhou) agora estava fora sem o passe: nada a completar
	end
	if bought then
		Registry.Remotes.NotifyPlayer(player, "STORE_THANKS", nil, "good")
		Registry.Remotes.Event:FireClient(player, "Bought", { kind = "Robux", id = key })
	end
end

local function taken(player: Player, key: string)
	if key == "Vip" then
		player:SetAttribute("Vip", nil)
		task.spawn(NameTag.Paint, player)
	end
end

-- a roupa e o rastro escolhidos, no boneco de agora (o rastro quem desenha é a tela de cada um: StoreFX)
local dress: (Player) -> ()
function dress(player: Player)
	local character, profile = player.Character, Registry.Data.Get(player)
	if not system or not character or not profile then
		return
	end
	local state = system.State(player)
	character:SetAttribute("RunTrail", state.Trail)
	if character:GetAttribute("Hidden") == true then -- escondido, a roupa entregaria o lugar: espera sair
		character:GetAttributeChangedSignal("Hidden"):Once(function()
			dress(player)
		end)
		return
	end
	Costume.Wear(character, state.Outfit)
end

local function carrying(character: Model): boolean
	return (tonumber(character:GetAttribute("Carrying")) or 0) > 0
end

-- de pé, livre e com o corpo à vista: só assim a pose e a dança (o corpo inteiro) fazem sentido
local function free(player: Player): Model?
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not character or not humanoid or humanoid.Health <= 0 or not root or not root:IsA("BasePart") then
		return nil
	end
	if character:GetAttribute("Knocked") == true or carrying(character) or character:GetAttribute("Skate") == true then
		return nil
	end
	if root.Anchored or humanoid.FloorMaterial == Enum.Material.Air then
		return nil -- escondido, numa cena ou no ar
	end
	return character
end

local function show(kind: string): (player: Player, id: string?) -> boolean
	return function(player, id)
		local character = free(player)
		if character then
			Registry.Remotes.Event:FireAllClients(kind, { UserId = player.UserId, Model = character, Id = id })
		end
		return character ~= nil
	end
end

-- a festa: o dinheiro em dobro é a conta do Bonus; as telas leem no Workspace até quando vai e quem deu (vale para quem entra no meio)
local function party(player: Player?, seconds: number?)
	Workspace:SetAttribute("PartyBy", if player then player.DisplayName else nil)
	Workspace:SetAttribute("PartyUntil", if seconds then Workspace:GetServerTimeNow() + seconds else nil)
	for _, other in Players:GetPlayers() do
		Registry.Economy.Push(other)
	end
	if player then
		Registry.Remotes.Event:FireAllClients("Party", { UserId = player.UserId, Name = player.DisplayName, Seconds = C.Items.Party.Fireworks })
	end
end

function Store.OnLoaded(player: Player)
	if system then
		system.OnLoaded(player)
	end
end

function Store.OnReady(player: Player)
	if system then
		system.OnReady(player)
	end
end

function Store.OnPlayerRemoving(player: Player)
	if system then
		system.Remove(player)
	end
end

function Store.Init()
	Players, Workspace = game:GetService("Players"), game:GetService("Workspace")
	Costume, NameTag = require(ReplicatedStorage.Shared.Costume), require(script.Parent.NameTag)
	local Market = game:GetService("MarketplaceService")

	local made = Store.Make({
		Cfg = C,
		Now = os.clock,
		PlayerById = function(id)
			return Players:GetPlayerByUserId(id)
		end,
		Profile = Registry.Data.Get,
		Save = Registry.Data.Save,
		Owns = function(player, passId)
			return Market:UserOwnsGamePassAsync(player.UserId, passId)
		end,
		Bought = function(player, passId)
			return (Market :: any):GetPassOwnershipAsync(player, passId).Owned == true
		end,
		Prompt = function(player, kind, id)
			if kind == "Pass" then
				Market:PromptGamePassPurchase(player, id)
			else
				Market:PromptProductPurchase(player, id)
			end
		end,
		Allow = function(player)
			return Registry.RateLimit.Allow(player, "Store", C.UseRate)
		end,
		Changed = function(player)
			Registry.Economy.Push(player)
		end,
		Granted = granted,
		Taken = taken,
		Party = party,
		PartyOver = party,
		Notify = function(player, key, args)
			Registry.Remotes.NotifyPlayer(player, key, args, "good")
		end,
		Pose = show("VipPose"),
		Dance = show("Dance"),
		Dress = dress,
		Free = function(player)
			local character = player.Character
			return character ~= nil and character.Parent ~= nil and character:GetAttribute("BaseWalkSpeed") ~= nil and not carrying(character)
		end,
		Speed = function(player, left)
			player:SetAttribute("TurboLeft", if left > 0 then left else nil)
			local character = player.Character
			local on = character and character:GetAttribute("FreeWalkSpeed") ~= character:GetAttribute("BaseWalkSpeed")
			if on ~= (left > 0) then -- só quando liga ou desliga: a velocidade não muda no meio
				Registry.Economy.RefreshSpeed(player)
			end
		end,
		Day = function()
			return (os.time() - 3 * 3600) // 86400 -- o dia do Brasil
		end,
		Restyle = function(player, id)
			if Registry.Escape and Registry.Escape.Restyle then
				Registry.Escape.Restyle(player, id)
			end
		end,
		Later = task.delay,
		Wait = task.wait,
		Time = os.time,
		Players = function()
			return Players:GetPlayers()
		end,
		Peek = Registry.Data.Peek,
		Cash = function(player, amount, mine)
			if mine then
				Registry.Remotes.NotifyPlayer(player, "CASH_GOT", { amount = amount }, "good")
			end
			local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
			if root and root:IsA("BasePart") then
				Registry.Remotes.Effect:FireAllClients("CashRain", root.Position)
			end
		end,
		Gave = function(player, from, key, amount)
			Registry.Remotes.Event:FireClient(player, "StoreGift", { Id = from.UserId, Name = from.DisplayName, Key = key, Amount = amount })
		end,
	})
	system = made

	Registry.Remotes.Store.OnServerInvoke = function(player: Player, action: any, id: any, to: any): (boolean, string?, any?)
		return made.Request(player, action, id, to)
	end
	local function watch(player: Player)
		player.CharacterAdded:Connect(function(character)
			task.spawn(NameTag.Paint, player, character)
			if character:WaitForChild("UpperTorso", 10) or character:FindFirstChild("Torso") then
				task.wait(0.3) -- o corpo de quem joga chega em pedaços: a roupa entra por cima dele inteiro
				dress(player)
			end
		end)
		if player.Character then -- o corpo chegou antes de a gente começar a ouvir
			task.spawn(NameTag.Paint, player)
		end
	end
	Players.PlayerAdded:Connect(watch)
	for _, player in Players:GetPlayers() do
		watch(player)
	end
	if Registry.Bonus then
		Registry.Bonus.Add("Passes", made.Times)
		Registry.Bonus.Add("Festa", function(player, kind)
			return if topping then 1 else made.PartyTimes(player, kind)
		end)
	end
	task.spawn(function()
		while true do
			task.wait(1)
			made.Step(1)
		end
	end)
	if not Rules.Open(C) then
		return -- nada à venda: nem fala com o Roblox
	end
	Market.PromptGamePassPurchaseFinished:Connect(made.OnPass)
	Market.PromptProductPurchaseFinished:Connect(function(userId, productId, bought)
		local player = Players:GetPlayerByUserId(userId)
		if player then
			made.OnProduct(player, productId, bought)
		end
	end)
	Market.ProcessReceipt = function(info: any): Enum.ProductPurchaseDecision
		local ok, done = pcall(made.Receipt, info)
		if not ok then
			warn("[Store] recibo falhou:", done)
		end
		return if ok and done == true then Enum.ProductPurchaseDecision.PurchaseGranted else Enum.ProductPurchaseDecision.NotProcessedYet
	end
end

return Store
