--[[
	ShopBook (ModuleScript em ReplicatedStorage > Shared)
	Acha um estabelecimento pelo id, seja a loja grande (Config.Shops), a lojinha (Config.SmallShops) ou o golpe grande (Config.BigHeists).
	Quem precisa de "a loja da zona" (HUD, arcos, seguranças, tutorial) continua lendo Config.Shops. Puro: o Lune testa.
	  ShopBook.FOLDERS             - as pastas do Workspace com prédios de roubar; o nome é também o da tabela no Config
	  ShopBook.Find(id)            - a definição de uma loja com caixa e estoque (grande ou lojinha), ou nil
	  ShopBook.Any(id)             - o mesmo, e os golpes grandes
	  ShopBook.Folder(id)          - a pasta do prédio dele no Workspace, ou nil
	  ShopBook.Ids()               - as lojas ligadas (grandes e lojinhas), em ordem alfabética
	  ShopBook.PerRound(id)        - quantos roubos de caixa ela aguenta por rodada
	  ShopBook.PromptDistance(id)  - o alcance do E no caixa e nos itens dela (studs)
	  ShopBook.InZone(zona)        - o id da lojinha ligada da zona, ou nil: a primeira delas (a linha do estoque na tela mostra uma só)
	  ShopBook.SmallIn(zona)       - as lojinhas ligadas da zona, da primeira para a segunda (a ordem do gerador)
	  ShopBook.ItemModel(id, item) - o nome do modelo do Blender do item daquela loja: "Item" .. item nas grandes, o próprio item na lojinha
]]

local Config = require(script.Parent.Config)
local SmallLootSpots = require(script.Parent.SmallLootSpots)

local ShopBook = {}

ShopBook.FOLDERS = { "Shops", "SmallShops", "BigHeists" }

function ShopBook.Find(id: any): any
	return Config.Shops[id] or Config.SmallShops[id]
end

function ShopBook.Any(id: any): any
	return ShopBook.Find(id) or Config.BigHeists[id]
end

function ShopBook.Folder(id: any): string?
	for _, folder in ShopBook.FOLDERS do
		if (Config :: any)[folder][id] then
			return folder
		end
	end
	return nil
end

function ShopBook.Ids(): { string }
	local ids = {}
	for _, shops: any in { Config.Shops, Config.SmallShops } :: { any } do
		for id, def in shops do
			if def.Enabled then
				table.insert(ids, id)
			end
		end
	end
	table.sort(ids)
	return ids
end

function ShopBook.PerRound(id: string): number
	return if Config.SmallShops[id] then Config.SmallShop.PerRound else Config.ShopStock.PerRound
end

function ShopBook.PromptDistance(id: string): number
	return if Config.SmallShops[id] then Config.SmallShop.PromptDistance else Config.Robbery.PromptDistance
end

-- o Config é um dicionário, sem ordem: a ordem das lojinhas é a dos itens delas (SmallLootSpots, gerado pelo builder/small_shops.py)
function ShopBook.SmallIn(zone: number): { string }
	local ids = {}
	for _, spot in SmallLootSpots do
		local def = Config.SmallShops[spot.ShopId]
		if def and def.Zone == zone and def.Enabled and not table.find(ids, spot.ShopId) then
			table.insert(ids, spot.ShopId)
		end
	end
	return ids
end

function ShopBook.InZone(zone: number): string?
	return ShopBook.SmallIn(zone)[1]
end

function ShopBook.ItemModel(id: any, item: string): string
	return if Config.SmallShops[id] then item else "Item" .. item
end

return ShopBook
