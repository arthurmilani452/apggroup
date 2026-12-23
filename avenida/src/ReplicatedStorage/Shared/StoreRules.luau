--[[
	StoreRules (ModuleScript em ReplicatedStorage > Shared)
	A loja de Robux: as contas, sem serviços do Roblox (o Lune testa: store_spec). cfg = Config.Store. Só visual: nada daqui dá
	dinheiro do jogo, velocidade, arma ou escudo.
	  StoreRules.ForSale(cfg, key)             -> esse item está à venda? (Pass e Product: com ID de verdade; Page: On)
	  StoreRules.Open(cfg)                     -> tem alguma coisa à venda? (sem nada, o botão da LOJA nem aparece)
	  StoreRules.ById(cfg, kind, id)           -> a chave do item desse número ("Pass" | "Product"), ou nil
	  StoreRules.HasReceipt(data, purchaseId)  -> essa compra já entrou no save?
	  StoreRules.AddParty(cfg, data, purchaseId) -> põe o recibo E uma festa a dar no save, juntos; false se o recibo já estava
	  StoreRules.TakeParty(data)               -> tira uma festa da conta (true se tinha)
	  StoreRules.Owed(data)                    -> quantas festas pagas ainda não aconteceram
	  StoreRules.Style(cfg, owned, chosen)     -> o estilo que aparece no skate: o escolhido, só com o passe; senão o Classico
	  StoreRules.SkateColor(cfg, style, label) -> a cor ("#RRGGBB") da peça `label` do modelo do skate nesse estilo, ou nil (não muda)
	  StoreRules.State(cfg, owned, data)       -> { Vip, Skate, Style, Owed } do State (os recibos nunca saem do servidor)
	data.Store = { Style, Owed, Receipts = { PurchaseId... } }; ausente ou estragado conta como vazio.
]]

local StoreRules = {}

local function item(cfg: any, key: any): any
	return if type(cfg) == "table" and type(cfg.Items) == "table" and type(key) == "string" then cfg.Items[key] else nil
end

local function realId(id: any): boolean
	return type(id) == "number" and id > 0 and id % 1 == 0
end

function StoreRules.ForSale(cfg: any, key: any): boolean
	local it = item(cfg, key)
	if not it then
		return false
	end
	return if it.Kind == "Page" then it.On == true else realId(it.Id)
end

function StoreRules.Open(cfg: any): boolean
	for _, key in cfg.Order do
		if StoreRules.ForSale(cfg, key) then
			return true
		end
	end
	return false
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

---------------------------------------------------------------------
-- O recibo e a festa
---------------------------------------------------------------------

-- a parte do save, arrumada (nunca nil): um campo estragado volta ao começo sem levar os outros
local function book(data: any): any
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

function StoreRules.Owed(data: any): number
	local owed = type(data.Store) == "table" and data.Store.Owed
	return if type(owed) == "number" and owed == owed and owed > 0 and owed < 1e6 then math.floor(owed) else 0
end

function StoreRules.HasReceipt(data: any, purchaseId: any): boolean
	local receipts = type(data.Store) == "table" and data.Store.Receipts
	return type(receipts) == "table" and table.find(receipts, purchaseId) ~= nil
end

function StoreRules.AddParty(cfg: any, data: any, purchaseId: any): boolean
	if type(purchaseId) ~= "string" or purchaseId == "" or StoreRules.HasReceipt(data, purchaseId) then
		return false
	end
	local store = book(data)
	table.insert(store.Receipts, purchaseId)
	while #store.Receipts > cfg.Items.Party.Keep do
		table.remove(store.Receipts, 1)
	end
	store.Owed += 1
	return true
end

function StoreRules.TakeParty(data: any): boolean
	if StoreRules.Owed(data) < 1 then
		return false
	end
	book(data).Owed -= 1
	return true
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

function StoreRules.State(cfg: any, owned: { [string]: boolean }, data: any): any
	local chosen = if type(data.Store) == "table" then data.Store.Style else nil
	return {
		Vip = owned.Vip == true,
		Skate = owned.Skate == true,
		Style = StoreRules.Style(cfg, owned.Skate == true, chosen),
		Owed = StoreRules.Owed(data),
	}
end

return StoreRules
