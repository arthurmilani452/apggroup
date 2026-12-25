--[[
	StoreRules (ModuleScript em ReplicatedStorage > Shared)
	A loja de Robux: as contas, sem serviços do Roblox (o Lune testa: store_spec). cfg = Config.Store; owned = { [chave] = true }, os passes que
	o Roblox confirmou. O que dá vantagem é tempo: dinheiro e treino em dobro, correr em dobro sem o malote. Nada de arma, escudo ou sorteio.
	  Vender
	  StoreRules.ForSale(cfg, key)             -> esse item está à venda? (Pass e Product: com ID de verdade; Page: On; grupo: algum do grupo)
	  StoreRules.Open(cfg)                     -> tem alguma coisa à venda? (sem nada, o botão da LOJA nem aparece)
	  StoreRules.Pages(cfg)                    -> { { Id, Items } }: só o que está à venda; até FEW cartelas ficam todas numa página só
	  StoreRules.ById(cfg, kind, id)           -> a chave do item desse número ("Pass" | "Product"), ou nil
	  StoreRules.Passes(cfg)                   -> as chaves dos passes à venda, na ordem de perguntar ao Roblox
	  StoreRules.Apart(cfg, key)               -> quanto custaria comprar separado o que vem no item (Gives e Turbos)
	  Ter
	  StoreRules.Owns(cfg, owned, key)         -> tem? (de graça, comprado, ou vindo dentro de outro)
	  StoreRules.Prizes(cfg, data)             -> as chaves dos prêmios (Kind "Prize") que o save diz que são dele (data.Plaza.Own)
	  StoreRules.Useless(cfg, owned, key)      -> não vale a pena vender: já tem o item, ou já tem tudo o que vem nele
	  StoreRules.Dances(cfg, owned)            -> as da roda, na ordem: { { Id, Mine } } (a que ele não tem só entra se estiver à venda)
	  StoreRules.Times(cfg, owned, what)       -> quantas vezes ("Rob" | "Farm" | "Train") os passes dele valem
	  StoreRules.Worn(cfg, owned, data, kind)  -> a roupa ("Outfit") ou o rastro ("Trail") que ele usa agora, ou nil
	  StoreRules.Wear(cfg, owned, data, kind, id) -> escolhe (id nil = tirar); false se não é dele
	  O recibo (o mesmo nunca vale duas vezes)
	  StoreRules.HasReceipt(data, purchaseId)  -> essa compra já entrou no save?
	  StoreRules.Add(cfg, data, key, purchaseId) -> põe o recibo E o que foi comprado no save, juntos; false se o recibo já estava
	  StoreRules.TakeParty(data) / Owed(data)  -> tira uma festa da conta (true se tinha) / quantas festas pagas ainda não aconteceram
	  O turbo (segundos guardados no save)
	  StoreRules.Turbo(data)                   -> quanto resta (s)
	  StoreRules.SpendTurbo(data, seconds)     -> gasta e devolve quanto resta
	  StoreRules.KitTurbo(cfg, data)           -> o turbo que vem no kit, uma vez na vida (true se deu agora)
	  O resto
	  StoreRules.Quiet(data, day) / SetQuiet(data, day) -> pediu para não ver mais ofertas neste dia?
	  StoreRules.Style(cfg, owned, chosen)     -> o estilo que aparece no skate: o escolhido, só com o passe; senão o Classico
	  StoreRules.SkateColor(cfg, style, label) -> a cor ("#RRGGBB") da peça `label` do modelo do skate nesse estilo, ou nil (não muda)
	  StoreRules.State(cfg, owned, data, day)  -> { Vip, Skate, Style, Owed, Own, Outfit, Trail, Turbo, Quiet } (os recibos nunca saem do servidor)
	data.Store = { Style, Owed, Receipts = { PurchaseId... }, Turbo, Kit, Outfit, Trail, Quiet }; ausente ou estragado conta como vazio.
]]

local StoreRules = {}

local FEW = 4 -- até tantas cartelas cabem lado a lado: uma página só
local TIMES = { "Rob", "Farm", "Train" }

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
			table.insert(pages, { Id = page.Id, Items = items })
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
	local times = 1
	if table.find(TIMES, what) then
		for key, on in owned do
			local it = on == true and item(cfg, key)
			if it and it.Kind == "Pass" and type(it[what]) == "number" then
				times *= it[what]
			end
		end
	end
	return times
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

function StoreRules.Add(cfg: any, data: any, key: any, purchaseId: any): boolean
	local it = item(cfg, key)
	if type(purchaseId) ~= "string" or purchaseId == "" or not it or it.Kind ~= "Product" or StoreRules.HasReceipt(data, purchaseId) then
		return false
	end
	local store = book(data)
	table.insert(store.Receipts, purchaseId)
	while #store.Receipts > cfg.Items.Party.Keep do
		table.remove(store.Receipts, 1)
	end
	if key == "Turbo" then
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
	local own = {}
	for key in cfg.Items do
		if StoreRules.Owns(cfg, owned, key) then
			own[key] = true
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
	}
end

return StoreRules
