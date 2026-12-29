--[[
	StoreRules (ModuleScript em ReplicatedStorage > Shared)
	A loja de Robux: as contas, sem serviços do Roblox (o Lune testa: store_spec). cfg = Config.Store; owned = { [chave] = true }, os passes que
	o Roblox confirmou. O que dá vantagem é tempo: dinheiro e treino que rendem mais, dinheiro na hora, correr em dobro sem o malote. Nada de arma, escudo ou sorteio.
	  Vender
	  StoreRules.ForSale(cfg, key)             -> esse item está à venda? (Pass e Product: com ID de verdade; Page: On; grupo: algum do grupo)
	  StoreRules.Open(cfg)                     -> tem alguma coisa à venda? (sem nada, o botão da LOJA nem aparece)
	  StoreRules.Pages(cfg)                    -> { { Id, Items, Even } }: só o que está à venda; até FEW cartelas ficam todas numa página só
	  StoreRules.ById(cfg, kind, id)           -> a chave do item desse número ("Pass" | "Product"), ou nil
	  StoreRules.Passes(cfg)                   -> as chaves dos passes à venda, na ordem de perguntar ao Roblox
	  StoreRules.Apart(cfg, key)               -> quanto custaria comprar separado o que vem no item (Gives e Turbos)
	  StoreRules.Step(cfg, owned, key)         -> o degrau da escadinha que a cartela mostra: o 2x e, para quem já tem ele, o 4x (o que tem Over)
	  StoreRules.Low(cfg, owned, key)          -> falta o degrau de baixo: ainda não dá para comprar esse
	  StoreRules.Cash(cfg, owned, data, key)   -> quanto essa mala de dinheiro dá AGORA para esse save: minutos da máquina dele, com os passes dele (sem a festa)
	  Ter
	  StoreRules.Owns(cfg, owned, key)         -> tem? (de graça, comprado, ou vindo dentro de outro)
	  StoreRules.Prizes(cfg, data)             -> as chaves dos prêmios (Kind "Prize") que o save diz que são dele (data.Plaza.Own)
	  StoreRules.Useless(cfg, owned, key)      -> não vale a pena vender: já tem o item (ou o degrau de cima dele), ou já tem tudo o que vem nele
	  StoreRules.Dances(cfg, owned)            -> as da roda, na ordem: { { Id, Mine } } (a que ele não tem só entra se estiver à venda)
	  StoreRules.Times(cfg, owned, what)       -> quantas vezes ("Rob" | "Farm" | "Train") os passes dele valem; de uma escadinha, só o maior degrau
	  StoreRules.Worn(cfg, owned, data, kind)  -> a roupa ("Outfit") ou o rastro ("Trail") que ele usa agora, ou nil
	  StoreRules.Wear(cfg, owned, data, kind, id) -> escolhe (id nil = tirar); false se não é dele
	  O recibo (o mesmo nunca vale duas vezes)
	  StoreRules.HasReceipt(data, purchaseId)  -> essa compra já entrou no save?
	  StoreRules.Add(cfg, data, key, purchaseId, more?) -> põe o recibo E o que foi comprado no save, juntos; false se o recibo já estava. more = { Amount } (o
	                                              dinheiro) ou, no produto de presente, { To, Name, At, Least } (para quem vai)
	  StoreRules.TakeParty(data) / Owed(data)  -> tira uma festa da conta (true se tinha) / quantas festas pagas ainda não aconteceram
	  O turbo (segundos guardados no save)
	  StoreRules.Turbo(data)                   -> quanto resta (s)
	  StoreRules.SpendTurbo(data, seconds)     -> gasta e devolve quanto resta
	  StoreRules.KitTurbo(cfg, data)           -> o turbo que vem no kit, uma vez na vida (true se deu agora)
	  O dinheiro na hora: quem viu um valor na cartela recebe pelo menos ele
	  StoreRules.Seen(data, key) / SetSeen(data, key, amount?) -> o valor que a pessoa viu ao abrir a compra (0 = nenhum)
	  O presente para outra pessoa (quem passa de um save para o outro é o Game/StoreGifts)
	  StoreRules.GiftKey(cfg, key)             -> o produto que dá `key` de presente, ou nil (sem número, ou o item não está à venda)
	  StoreRules.Bag(data)                     -> os que ele pagou e ainda não chegaram em ninguém: { { Id, Key, To?, Name?, At?, Least? } }
	  StoreRules.Drop(data, purchaseId)        -> esse já chegou: sai do save de quem pagou
	  StoreRules.HasGift(data, purchaseId)     -> esse presente já entrou no save de quem recebe?
	  StoreRules.Refuses(cfg, owned, data, key) -> por que essa pessoa não pode receber ("GIFT_HAS" | "GIFT_FULL"), ou nil
	  StoreRules.Receive(cfg, owned, data, key, purchaseId, amount?) -> põe o presente E o número da compra no save de quem recebe, juntos; false se já estava
	  StoreRules.Got(cfg, data)                -> as chaves dos passes que ele ganhou de presente: valem como os comprados, para sempre
	  O resto
	  StoreRules.Quiet(data, day) / SetQuiet(data, day) -> pediu para não ver mais ofertas neste dia?
	  StoreRules.Style(cfg, owned, chosen)     -> o estilo que aparece no skate: o escolhido, só com o passe; senão o Classico
	  StoreRules.SkateColor(cfg, style, label) -> a cor ("#RRGGBB") da peça `label` do modelo do skate nesse estilo, ou nil (não muda)
	  StoreRules.State(cfg, owned, data, day)  -> { Vip, Skate, Style, Owed, Own, Outfit, Trail, Turbo, Quiet, Cash, Bag } (os recibos nunca saem do servidor).
	                                              Cash[mala] = quanto ela dá agora; Bag = { { Key, Name?, Moving } } os presentes pagos e guardados
	data.Store = { Style, Owed, Receipts = { PurchaseId... }, Turbo, Kit, Outfit, Trail, Quiet, Seen = { [mala] = valor }, Bag = { presente... },
	Got = { Own = { [passe] = true }, Ids = { PurchaseId... } } }; ausente ou estragado conta como vazio.
]]

local Formulas = require(script.Parent.Formulas)
local LevelRules = require(script.Parent.LevelRules)

local StoreRules = {}

local FEW = 4 -- até tantas cartelas cabem lado a lado: uma página só
local TIMES = { "Rob", "Farm", "Train" }
local GIFTS = 100 -- quantos números de presente recebido ficam no save

-- um presente pago. To = para quem vai (nil = guardado, esperando quem pagou escolher); At = desde quando ele está a caminho (segundos Unix); Least = o
-- valor que quem pagou viu; Sent = já entrou na memória de quem recebe
export type Gift = { Id: string, Key: string, To: number?, Name: string?, At: number?, Least: number?, Sent: boolean? }

local function item(cfg: any, key: any): any
	return if type(cfg) == "table" and type(cfg.Items) == "table" and type(key) == "string" then cfg.Items[key] else nil
end

local function realId(id: any): boolean
	return type(id) == "number" and id > 0 and id % 1 == 0
end

---------------------------------------------------------------------
-- Vender
---------------------------------------------------------------------

function StoreRules.ForSale(cfg: any, key: any): boolean
	local it = item(cfg, key)
	if it then
		return if it.Kind == "Page" then it.On == true else (it.Kind == "Pass" or it.Kind == "Product") and realId(it.Id)
	end
	local group = if type(cfg) == "table" and type(cfg.Groups) == "table" and type(key) == "string" then cfg.Groups[key] else nil
	for _, member in group or {} do
		if StoreRules.ForSale(cfg, member) then
			return true
		end
	end
	return false
end

function StoreRules.Pages(cfg: any): { any }
	local pages, all = {}, {}
	for _, page in cfg.Pages do
		local items = {}
		for _, key in page.Items do
			if StoreRules.ForSale(cfg, key) then
				table.insert(items, key)
			end
		end
		if #items > 0 then
			table.insert(pages, { Id = page.Id, Items = items, Even = page.Even })
			table.move(all, 1, #all, #items + 1) -- numa página só, o estilo vem na frente: VIP, SKATE e FESTA, como sempre foi
			table.move(items, 1, #items, 1, all)
		end
	end
	return if #pages > 1 and #all <= FEW then { { Id = "Tudo", Items = all } } else pages
end

function StoreRules.Open(cfg: any): boolean
	return #StoreRules.Pages(cfg) > 0
end

function StoreRules.ById(cfg: any, kind: string, id: any): string?
	if not realId(id) then
		return nil
	end
	for key, it in cfg.Items do
		if it.Kind == kind and it.Id == id then
			return key
		end
	end
	return nil
end

-- os passes à venda, os que mexem no dinheiro na frente: o servidor pergunta ao Roblox um por um
function StoreRules.Passes(cfg: any): { string }
	local list = {}
	for key, it in cfg.Items do
		if it.Kind == "Pass" and StoreRules.ForSale(cfg, key) then
			table.insert(list, key)
		end
	end
	local function weight(key: string): number
		local it = cfg.Items[key]
		return if it.Farm or it.Train then 0 elseif it.Gives then 1 elseif it.Type then 3 else 2
	end
	table.sort(list, function(a, b)
		local x, y = weight(a), weight(b)
		return if x ~= y then x < y else a < b
	end)
	return list
end

function StoreRules.Apart(cfg: any, key: string): number
	local it = item(cfg, key)
	local total = 0
	for _, given in it and it.Gives or {} do
		total += cfg.Items[given].Price or 0
	end
	return total + (it and it.Turbos or 0) * (cfg.Items.Turbo and cfg.Items.Turbo.Price or 0)
end

---------------------------------------------------------------------
-- Ter
---------------------------------------------------------------------

function StoreRules.Owns(cfg: any, owned: { [string]: boolean }, key: any): boolean
	local it = item(cfg, key)
	if not it then
		return false
	elseif it.Kind == "Free" or owned[key] == true then
		return true
	end
	for from in owned do
		local gives = owned[from] == true and cfg.Items[from] and cfg.Items[from].Gives
		if gives and table.find(gives, key) then
			return true
		end
	end
	return false
end

function StoreRules.Prizes(cfg: any, data: any): { string }
	local list = {}
	local own = if type(data.Plaza) == "table" then data.Plaza.Own else nil
	for key, mine in if type(own) == "table" then own else {} do
		local it = item(cfg, key)
		if mine == true and it and it.Kind == "Prize" then -- só prêmio: um save estragado nunca vira um passe
			table.insert(list, key)
		end
	end
	table.sort(list)
	return list
end

function StoreRules.Useless(cfg: any, owned: { [string]: boolean }, key: any): boolean
	if StoreRules.Owns(cfg, owned, key) then
		return true
	end
	for up, on in owned do
		local over = on == true and item(cfg, up)
		if over and over.Over == key then
			return true -- tem o 4x: o 2x não acrescenta nada
		end
	end
	local gives = item(cfg, key) and item(cfg, key).Gives
	for _, given in gives or {} do
		if not StoreRules.Owns(cfg, owned, given) then
			return false
		end
	end
	return gives ~= nil
end

function StoreRules.Dances(cfg: any, owned: { [string]: boolean }): { any }
	local list = {}
	for _, id in cfg.Wheel.Order do
		local mine = StoreRules.Owns(cfg, owned, id)
		if mine or StoreRules.ForSale(cfg, id) then
			table.insert(list, { Id = id, Mine = mine })
		end
	end
	return list
end

function StoreRules.Times(cfg: any, owned: { [string]: boolean }, what: string): number
	local best: { [string]: number } = {}
	if table.find(TIMES, what) then
		for key, on in owned do
			local it = on == true and item(cfg, key)
			if it and it.Kind == "Pass" and type(it[what]) == "number" then
				local root = it.Over or key
				best[root] = math.max(best[root] or 1, it[what]) -- o 2x e o 4x são o mesmo assunto: o total é 4, não 8
			end
		end
	end
	local times = 1
	for _, x in best do
		times *= x
	end
	return times
end

function StoreRules.Step(cfg: any, owned: { [string]: boolean }, key: string): string
	for up, it in cfg.Items do
		if it.Over == key and (StoreRules.Owns(cfg, owned, up) or StoreRules.Owns(cfg, owned, key) and StoreRules.ForSale(cfg, up)) then
			return up
		end
	end
	return key
end

function StoreRules.Low(cfg: any, owned: { [string]: boolean }, key: any): boolean
	local it = item(cfg, key)
	return it ~= nil and it.Over ~= nil and not StoreRules.Owns(cfg, owned, it.Over)
end

function StoreRules.Cash(cfg: any, owned: { [string]: boolean }, data: any, key: any): number
	local it = item(cfg, key)
	if not it or not it.Minutes then
		return 0
	end
	local level = math.max(LevelRules.Level(data), cfg.CashFloor)
	return math.floor(Formulas.FarmIncome(level) * 60 * it.Minutes * StoreRules.Times(cfg, owned, "Farm"))
end

local function text(value: any): boolean
	return type(value) == "string" and value ~= ""
end

local function money(value: any): number
	return if type(value) == "number" and value == value and value > 0 and value < 1e30 then math.floor(value) else 0
end

-- os presentes pagos, sem o que veio torto nem o repetido. As tabelas são as do save: mexer numa é mexer nele
local function bagOf(value: any): { Gift }
	local list: { Gift }, seen = {}, {}
	for _, gift in if type(value) == "table" then value else {} do
		if type(gift) == "table" and text(gift.Id) and text(gift.Key) and not seen[gift.Id] then
			seen[gift.Id] = true
			gift.To = if type(gift.To) == "number" then gift.To else nil
			gift.Name = if gift.To and text(gift.Name) then gift.Name else nil
			gift.At = if gift.To and type(gift.At) == "number" and gift.At == gift.At then gift.At else nil
			gift.Least = if gift.To and money(gift.Least) > 0 then money(gift.Least) else nil
			gift.Sent = if gift.To and gift.Sent == true then true else nil
			table.insert(list, gift)
		end
	end
	return list
end

local function gotOf(value: any): { Own: { [string]: boolean }, Ids: { string } }
	local got = { Own = {}, Ids = {} }
	for key, mine in if type(value) == "table" and type(value.Own) == "table" then value.Own else {} do
		if text(key) and mine == true then
			got.Own[key] = true
		end
	end
	for _, id in if type(value) == "table" and type(value.Ids) == "table" then value.Ids else {} do
		if text(id) then
			table.insert(got.Ids, id)
		end
	end
	return got
end

local function book(data: any): any -- a parte do save, arrumada (nunca nil): um campo estragado volta ao começo sem levar os outros
	local store = data.Store
	if type(store) ~= "table" then
		store = {}
		data.Store = store
	end
	if type(store.Receipts) ~= "table" then
		store.Receipts = {}
	end
	store.Owed = StoreRules.Owed(data)
	store.Bag, store.Got = bagOf(store.Bag), gotOf(store.Got)
	if type(store.Seen) ~= "table" then
		store.Seen = {}
	end
	return store
end

local function field(data: any, name: string): any
	return if type(data.Store) == "table" then data.Store[name] else nil
end

function StoreRules.Worn(cfg: any, owned: { [string]: boolean }, data: any, kind: string): string?
	local id = field(data, kind)
	local it = item(cfg, id)
	return if it and it.Type == kind and StoreRules.Owns(cfg, owned, id) then id else nil
end

function StoreRules.Wear(cfg: any, owned: { [string]: boolean }, data: any, kind: string, id: any): boolean
	if id ~= nil then
		local it = item(cfg, id)
		if not it or it.Type ~= kind or not StoreRules.Owns(cfg, owned, id) then
			return false
		end
	end
	book(data)[kind] = id or ""
	return true
end

---------------------------------------------------------------------
-- O recibo, a festa e o turbo
---------------------------------------------------------------------

local function whole(value: any, top: number): number
	return if type(value) == "number" and value == value and value > 0 and value <= top then math.floor(value) else 0
end

function StoreRules.Owed(data: any): number
	return whole(field(data, "Owed"), 1e6)
end

function StoreRules.HasReceipt(data: any, purchaseId: any): boolean
	local receipts = field(data, "Receipts")
	return type(receipts) == "table" and table.find(receipts, purchaseId) ~= nil
end

function StoreRules.Turbo(data: any): number
	return whole(field(data, "Turbo"), 1e6)
end

local function addTurbo(cfg: any, data: any, times: number)
	local it = cfg.Items.Turbo
	book(data).Turbo = math.min(math.max(it.Max, StoreRules.Turbo(data)), StoreRules.Turbo(data) + it.Seconds * times)
end

local function addMoney(data: any, amount: number)
	local has = data.Wallet
	data.Wallet = (if type(has) == "number" and has == has then has else 0) + money(amount)
end

function StoreRules.Seen(data: any, key: string): number
	local seen = field(data, "Seen")
	return if type(seen) == "table" then money(seen[key]) else 0
end

function StoreRules.SetSeen(data: any, key: string, amount: number?)
	book(data).Seen[key] = amount
end

function StoreRules.Add(cfg: any, data: any, key: any, purchaseId: any, more: { [string]: any }?): boolean
	local it = item(cfg, key)
	if type(purchaseId) ~= "string" or purchaseId == "" or not it or it.Kind ~= "Product" or StoreRules.HasReceipt(data, purchaseId) then
		return false
	end
	local store = book(data)
	table.insert(store.Receipts, purchaseId)
	while #store.Receipts > cfg.Items.Party.Keep do
		table.remove(store.Receipts, 1)
	end
	local extra = more or {}
	if it.GiftOf then
		table.insert(store.Bag, { Id = purchaseId, Key = it.GiftOf, To = extra.To, Name = extra.Name, At = extra.At, Least = extra.Least })
	elseif it.Minutes then
		addMoney(data, extra.Amount)
		store.Seen[key] = nil
	elseif key == "Turbo" then
		addTurbo(cfg, data, 1)
	else
		store.Owed += 1
	end
	return true
end

function StoreRules.TakeParty(data: any): boolean
	if StoreRules.Owed(data) < 1 then
		return false
	end
	book(data).Owed -= 1
	return true
end

function StoreRules.SpendTurbo(data: any, seconds: number): number
	local left = math.max(0, StoreRules.Turbo(data) - math.max(0, math.floor(seconds)))
	book(data).Turbo = left
	return left
end

function StoreRules.KitTurbo(cfg: any, data: any): boolean
	if field(data, "Kit") == true then
		return false
	end
	book(data).Kit = true
	addTurbo(cfg, data, cfg.Items.Kit.Turbos)
	return true
end

---------------------------------------------------------------------
-- O presente para outra pessoa
---------------------------------------------------------------------

function StoreRules.GiftKey(cfg: any, key: any): string?
	local product = if type(key) == "string" then "Gift_" .. key else nil
	local it = item(cfg, product)
	return if it and it.GiftOf == key and StoreRules.ForSale(cfg, key) and StoreRules.ForSale(cfg, product) then product else nil
end

function StoreRules.Bag(data: any): { Gift }
	return bagOf(field(data, "Bag"))
end

function StoreRules.Drop(data: any, purchaseId: string)
	local bag = book(data).Bag
	for i = #bag, 1, -1 do
		if bag[i].Id == purchaseId then
			table.remove(bag, i)
		end
	end
end

function StoreRules.HasGift(data: any, purchaseId: string): boolean
	return type(data) == "table" and table.find(gotOf(field(data, "Got")).Ids, purchaseId) ~= nil
end

function StoreRules.Got(cfg: any, data: any): { string }
	local list = {}
	for key in gotOf(field(data, "Got")).Own do
		local it = item(cfg, key)
		if it and it.Kind == "Pass" then
			table.insert(list, key)
		end
	end
	table.sort(list)
	return list
end

-- cabe mais um turbo inteiro no que ele já tem guardado?
function StoreRules.Full(cfg: any, data: any): boolean
	local it = cfg.Items.Turbo
	return StoreRules.Turbo(data) + it.Seconds > it.Max
end

function StoreRules.Refuses(cfg: any, owned: { [string]: boolean }, data: any, key: string): string?
	if cfg.Items[key].Kind == "Pass" then
		return if StoreRules.Useless(cfg, owned, key) then "GIFT_HAS" else nil
	end
	return if key == "Turbo" and StoreRules.Full(cfg, data) then "GIFT_FULL" else nil
end

function StoreRules.Receive(cfg: any, owned: { [string]: boolean }, data: any, key: string, purchaseId: string, amount: number?): boolean
	local it = item(cfg, key)
	if not it or not text(purchaseId) or StoreRules.HasGift(data, purchaseId) then
		return false
	end
	local got = book(data).Got
	table.insert(got.Ids, purchaseId)
	while #got.Ids > GIFTS do
		table.remove(got.Ids, 1)
	end
	if it.Minutes then
		addMoney(data, amount or 0)
	elseif key == "Turbo" then
		addTurbo(cfg, data, 1)
	elseif it.Kind == "Pass" then
		got.Own[key] = true
		if it.Turbos then
			StoreRules.KitTurbo(cfg, data)
		end
		-- a roupa ou o rastro já sai no corpo de quem não está usando outro
		local mine = table.clone(owned)
		mine[key] = true
		for _, id in it.Gives or { key } do
			local kind = cfg.Items[id].Type
			if (kind == "Outfit" or kind == "Trail") and not StoreRules.Worn(cfg, mine, data, kind) then
				StoreRules.Wear(cfg, mine, data, kind, id)
			end
		end
	end
	return true
end

function StoreRules.Quiet(data: any, day: number): boolean
	return field(data, "Quiet") == day
end

function StoreRules.SetQuiet(data: any, day: number)
	book(data).Quiet = day
end

---------------------------------------------------------------------
-- O estilo do skate
---------------------------------------------------------------------

function StoreRules.Style(cfg: any, owned: boolean, chosen: any): string
	local skates = cfg.Skates
	return if owned and type(chosen) == "string" and skates.Styles[chosen] then chosen else skates.Order[1]
end

function StoreRules.SkateColor(cfg: any, style: any, label: string): string?
	local found = if type(style) == "string" then cfg.Skates.Styles[style] else nil
	return if found then found.Colors[label] else nil
end

---------------------------------------------------------------------
-- A tela
---------------------------------------------------------------------

function StoreRules.State(cfg: any, owned: { [string]: boolean }, data: any, day: number?): any
	local own, cash, bag = {}, {}, {}
	for key, it in cfg.Items do
		if not it.GiftOf and StoreRules.Owns(cfg, owned, key) then
			own[key] = true
		end
		if it.Minutes and StoreRules.ForSale(cfg, key) then
			cash[key] = StoreRules.Cash(cfg, owned, data, key)
		end
	end
	for _, gift in StoreRules.Bag(data) do
		if item(cfg, gift.Key) then
			table.insert(bag, { Key = gift.Key, Name = gift.Name, Moving = gift.To ~= nil })
		end
	end
	return {
		Vip = owned.Vip == true,
		Skate = owned.Skate == true,
		Style = StoreRules.Style(cfg, owned.Skate == true, field(data, "Style")),
		Owed = StoreRules.Owed(data),
		Own = own,
		Outfit = StoreRules.Worn(cfg, owned, data, "Outfit"),
		Trail = StoreRules.Worn(cfg, owned, data, "Trail"),
		Turbo = StoreRules.Turbo(data),
		Quiet = day ~= nil and StoreRules.Quiet(data, day),
		Cash = cash,
		Bag = bag,
	}
end

return StoreRules
