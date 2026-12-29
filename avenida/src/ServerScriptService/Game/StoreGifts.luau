--[[
	StoreGifts (servidor): DAR DE PRESENTE um item da loja de Robux a outra pessoa do servidor. É uma parte do Game/Store, que cuida do recibo; as contas do
	save são do Shared/StoreRules. Só o servidor diz quem pode receber, e diz antes de cobrar.
	UMA COMPRA, UM PRESENTE, mesmo com o servidor caindo no meio. A ordem é a garantia:
	  1. o presente entra no save de quem PAGOU (Bag), junto com o recibo e com o nome de quem vai receber. Gravou: só então a compra é confirmada (Store.Receipt);
	  2. entra no save de quem RECEBE (Got), junto com o número da compra, e grava. O mesmo número nunca entra duas vezes;
	  3. gravado lá, sai do save de quem pagou.
	Caiu entre um passo e outro: na próxima vez que quem pagou entrar, o servidor olha o save de quem ia receber (Resume). Já tem o número: era só tirar daqui. Não
	tem, e já passou GiftSettle (o tempo de qualquer servidor antigo acabar de gravar): o presente fica livre, e quem pagou escolhe outra pessoa na LOJA.
	Quem ia receber saiu ou já ganhou a mesma coisa de outro: fica guardado do mesmo jeito, já pago.
	  StoreGifts.Make(core) -> gifts     core = { Cfg, Deps, Seat, Writable, Own, Try } do Store.Make
	  gifts.Who(player, item)            -> (ok, motivo?, { { Id, Name, Why?, Amount? } }) quem está aqui, por que não pode receber, e quanto essa mala dá para ela
	  gifts.Ask(player, item, para quem) -> (ok, motivo?) confere tudo e abre a compra do Roblox
	  gifts.Hand(player, item, para quem) -> (ok, motivo?) entrega um que já está pago e guardado
	  gifts.Closed(player, item, comprou?)  a janela de compra fechou
	  gifts.Aim(player, item) -> { To, Name, At, Least }   para quem é a compra que acabou de chegar (vazio = ninguém sabe: fica guardado)
	  gifts.Send(player, compra, dados)  o recibo está gravado: passo 2
	  gifts.Resume(player)               quem pagou entrou no jogo: resolve o que ficou no meio, e avisa do que está guardado
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.StoreRules)

local StoreGifts = {}

export type Giving = { Key: string, To: number, Name: string, Least: number?, At: number, Bought: boolean? }
type Core = {
	Cfg: any,
	Deps: any,
	Seat: (player: any) -> any,
	Writable: (player: any) -> any?,
	Own: (player: any, key: string, bought: boolean, now: boolean?) -> (),
	Try: (what: string, fn: (...any) -> ...any, ...any) -> (boolean, any),
}

function StoreGifts.Make(core: Core)
	local gifts = {}
	local cfg, deps, try = core.Cfg, core.Deps, core.Try
	local held: { [string]: { By: any, At: number } } = {} -- "id:item" -> alguém já está pagando esse item para essa pessoa
	local moving: { [string]: boolean } = {} -- a compra que está mudando de save agora

	local function place(id: number, key: string): string
		return id .. ":" .. key
	end

	local function find(data: any, id: string): Rules.Gift?
		for _, gift in if data then Rules.Bag(data) else {} do
			if gift.Id == id then
				return gift
			end
		end
		return nil
	end

	-- um guardado desse item, que não está a caminho de ninguém
	local function kept(data: any, key: string): Rules.Gift?
		for _, gift in Rules.Bag(data) do
			if gift.Key == key and not gift.To and not moving[gift.Id] then
				return gift
			end
		end
		return nil
	end

	-- por que essa pessoa não pode receber, pelo que o servidor já sabe (nil = pode)
	local function refuses(player: any, to: any, key: string): string?
		if not to then
			return "GIFT_GONE"
		elseif to == player then
			return "STORE_FAILED" -- para si mesmo é o botão do preço
		end
		local profile = core.Writable(to)
		if not profile or not core.Seat(to).asked then
			return "GIFT_WAIT"
		end
		local other = held[place(to.UserId, key)]
		if other and other.By ~= player and cfg.Items[key].Kind == "Pass" and deps.Now() - other.At < cfg.GiftHold then
			return "GIFT_BUSY"
		end
		return Rules.Refuses(cfg, core.Seat(to).owned, profile.Data, key)
	end

	-- e perguntando ao Roblox: ela pode ter comprado o passe pelo site agora há pouco. Sem resposta, ninguém é cobrado
	local function sure(player: any, to: any, key: string): string?
		local why = refuses(player, to, key)
		if why or cfg.Items[key].Kind ~= "Pass" then
			return why
		end
		local ok, owns = pcall(deps.Owns, to, cfg.Items[key].Id)
		if not ok then
			return "STORE_FAILED"
		end
		return if owns == true then "GIFT_HAS" else refuses(player, to, key) -- (a resposta demorou: olha de novo)
	end

	local function target(id: any): any
		return if type(id) == "number" and id == id then deps.PlayerById(id) else nil
	end

	function gifts.Who(player: any, key: any): (boolean, string?, any?)
		local profile = core.Writable(player)
		if not profile or type(key) ~= "string" or not (Rules.GiftKey(cfg, key) or cfg.Items[key] and kept(profile.Data, key)) then
			return false, "STORE_SOON", nil
		end
		local can, cannot = {}, {}
		for _, to in deps.Players() do
			if to ~= player then
				local why = refuses(player, to, key)
				local theirs = core.Writable(to)
				local amount = if cfg.Items[key].Minutes and theirs then Rules.Cash(cfg, core.Seat(to).owned, theirs.Data, key) else nil
				table.insert(if why then cannot else can, { Id = to.UserId, Name = to.DisplayName, Why = why, Amount = amount })
			end
		end
		table.move(cannot, 1, #cannot, #can + 1, can)
		return true, nil, can
	end

	function gifts.Ask(player: any, key: any, id: any): (boolean, string?)
		local product = Rules.GiftKey(cfg, key)
		if not product then
			return false, "STORE_SOON"
		elseif not core.Writable(player) then
			return false, "STORE_FAILED" -- sem poder gravar o recibo, nem começa a venda
		end
		local seat = core.Seat(player)
		if seat.giving and seat.giving.Bought and deps.Now() - seat.giving.At < cfg.GiftHold then
			return false, "GIFT_ONE" -- o recibo do outro ainda não chegou: trocar de pessoa agora mandaria o presente errado
		end
		local to = target(id)
		local why = sure(player, to, key)
		if why then
			return false, why
		end
		local least = if cfg.Items[key].Minutes then Rules.Cash(cfg, core.Seat(to).owned, core.Writable(to).Data, key) else nil
		seat.giving = { Key = key, To = to.UserId, Name = to.DisplayName, Least = least, At = deps.Now() }
		held[place(to.UserId, key)] = { By = player, At = deps.Now() }
		deps.Prompt(player, "Product", cfg.Items[product].Id)
		return true, nil
	end

	local function release(player: any, id: number?, key: string)
		local spot = if id then place(id, key) else ""
		if held[spot] and held[spot].By == player then
			held[spot] = nil
		end
	end

	function gifts.Closed(player: any, key: string, bought: boolean)
		local seat = core.Seat(player)
		local giving: Giving? = seat.giving
		if not giving or giving.Key ~= key then
			return
		elseif bought then
			giving.Bought, giving.At = true, deps.Now()
		else
			release(player, giving.To, key)
			seat.giving = nil
		end
	end

	function gifts.Aim(player: any, key: string): { [string]: any }
		local seat = core.Seat(player)
		local giving: Giving? = seat.giving
		if not giving or giving.Key ~= key then
			return {}
		end
		seat.giving = nil
		return { To = giving.To, Name = giving.Name, Least = giving.Least, At = deps.Time() }
	end

	---------------------------------------------------------------------
	-- De um save para o outro
	---------------------------------------------------------------------

	-- não chegou em ninguém: fica guardado, e quem pagou escolhe de novo
	local function free(player: any, gift: Rules.Gift, why: string?)
		local name = gift.Name
		release(player, gift.To, gift.Key)
		gift.To, gift.Name, gift.At, gift.Least, gift.Sent = nil, nil, nil, nil, nil
		if why then
			try("o aviso", deps.Notify, player, why, { name = name })
		end
		try("o aviso", deps.Notify, player, "GIFT_KEPT")
		try("o State", deps.Changed, player)
	end

	-- gravado no save de quem recebe: sai do de quem pagou. Se esta gravação falhar, o Resume acha o número lá e tira daqui depois
	local function finish(player: any, gift: Rules.Gift, data: any)
		local name = gift.Name
		release(player, gift.To, gift.Key)
		Rules.Drop(data, gift.Id)
		try("o aviso", deps.Notify, player, "GIFT_SENT", { name = name })
		try("o State", deps.Changed, player)
		try("o save", deps.Save, player)
	end

	-- já está no save de quem recebe: passa a valer agora, e a tela dela mostra quem deu
	local function arrive(to: any, from: any, key: string, amount: number?)
		if cfg.Items[key].Kind == "Pass" then
			core.Seat(to).got[key] = true
			core.Own(to, key, false, true)
			local profile = deps.Profile(to)
			if cfg.Items[key].Turbos and profile then
				try("o turbo", deps.Speed, to, Rules.Turbo(profile.Data))
			end
		elseif key == "Turbo" then
			try("o turbo", deps.Speed, to, Rules.Turbo(deps.Profile(to).Data))
		else
			try("a chuva de notas", deps.Cash, to, amount or 0, false)
		end
		try("o State", deps.Changed, to)
		try("a cena do presente", deps.Gave, to, from, key, amount)
	end

	-- quem ia receber não está aqui, e o presente pode ter chegado nela antes de o servidor cair: o save dela é que sabe. Devolve se é para olhar de novo depois
	local function settle(player: any, gift: Rules.Gift, data: any): boolean
		local ok, known, theirs = pcall(deps.Peek, gift.To)
		if deps.Profile(player) == nil or deps.Profile(player).Data ~= data then
			return false -- quem pagou saiu enquanto isso: fica para a próxima vez
		elseif ok and known == true and Rules.HasGift(theirs, gift.Id) then
			finish(player, gift, data)
			return false
		elseif ok and known == true and deps.Time() - (gift.At or 0) >= cfg.GiftSettle then
			free(player, gift)
			return false
		end
		return true
	end

	local function hand(player: any, gift: Rules.Gift, data: any): boolean
		local to = deps.PlayerById(gift.To)
		local theirs = to and core.Writable(to)
		if not theirs then
			if to and gift.Sent then
				return true -- está entrando (ou não consegue gravar agora)
			elseif gift.Sent then
				return settle(player, gift, data)
			end
			free(player, gift, "GIFT_GONE")
			return false
		end
		if not Rules.HasGift(theirs.Data, gift.Id) then
			local why = refuses(player, to, gift.Key)
			if why == "GIFT_WAIT" and gift.Sent then
				return true
			elseif why then
				free(player, gift, why)
				return false
			end
			local owned = core.Seat(to).owned
			local amount = if cfg.Items[gift.Key].Minutes then math.max(Rules.Cash(cfg, owned, theirs.Data, gift.Key), gift.Least or 0) else nil
			Rules.Receive(cfg, owned, theirs.Data, gift.Key, gift.Id, amount)
			gift.Sent = true
			arrive(to, player, gift.Key, amount)
		end
		if not deps.Save(to) then
			return true -- está na memória dela, mas ainda não no save: enquanto isso, o presente continua no de quem pagou
		end
		finish(player, gift, data)
		return false
	end

	local function pass(player: any, id: string, from: any?)
		local profile = deps.Profile(player)
		local data = from or (profile and profile.Data)
		local gift = find(data, id)
		if moving[id] or not gift or not gift.To or not cfg.Items[gift.Key] then
			return
		end
		moving[id] = true
		local ok, again = try("o presente", hand, player, gift, data)
		moving[id] = nil
		if again == true or not ok then
			deps.Later(cfg.GiftRetry, function()
				pass(player, id)
			end)
		end
	end

	function gifts.Send(player: any, id: string, data: any)
		local gift = find(data, id)
		if gift and not gift.To then
			free(player, gift) -- ninguém sabe para quem era (o recibo chegou numa outra visita)
		else
			pass(player, id, data)
		end
	end

	function gifts.Hand(player: any, key: any, id: any): (boolean, string?)
		local profile = core.Writable(player)
		if not profile or type(key) ~= "string" or not cfg.Items[key] or not kept(profile.Data, key) then
			return false, "STORE_FAILED"
		end
		local to = target(id)
		local why = sure(player, to, key)
		local gift = kept(profile.Data, key) -- (a pergunta ao Roblox demora: outro toque pode ter levado esse)
		if why or not gift then
			return false, why or "STORE_FAILED"
		end
		moving[gift.Id] = true
		gift.To, gift.Name, gift.At, gift.Sent = to.UserId, to.DisplayName, deps.Time(), nil
		gift.Least = if cfg.Items[key].Minutes then Rules.Cash(cfg, core.Seat(to).owned, core.Writable(to).Data, key) else nil
		local ok, saved = try("o save", deps.Save, player) -- para quem vai fica gravado antes de ir
		moving[gift.Id] = nil
		if not ok or saved ~= true then
			gift.To, gift.Name, gift.At, gift.Least = nil, nil, nil, nil
			return false, "STORE_FAILED"
		end
		pass(player, gift.Id, profile.Data)
		return true, nil
	end

	function gifts.Resume(player: any)
		local profile = core.Writable(player)
		local waiting = false
		for _, gift in if profile then Rules.Bag(profile.Data) else {} do
			if gift.To then
				gift.Sent = true -- talvez: o save de quem recebe é que diz
				deps.Later(0, function()
					pass(player, gift.Id)
				end)
			else
				waiting = waiting or cfg.Items[gift.Key] ~= nil
			end
		end
		if waiting then
			try("o aviso", deps.Notify, player, "GIFT_KEPT")
		end
	end

	return gifts
end

return StoreGifts
