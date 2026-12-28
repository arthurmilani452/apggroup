--[[
	AlbumRules: o álbum de figurinhas (Config.Album), sem Roblox (o Lune testa). Cada item de vitrine que a pessoa entrega cola a figurinha dele, e a
	fonte é o save da estante de troféus (TrophyRules): ninguém perde o que já tinha. Uma página por loja, tirada da lista dos troféus: loja nova
	vira página sozinha. `itens` = os troféus do save (ou o TrophyRules.Decode do State); `pegos` = as lojas que já deram o prêmio.
	  AlbumRules.Pages               - as páginas, por zona (a loja grande e depois as lojinhas): { Index, ShopId, Zone, Big, Items = { troféu } }
	  AlbumRules.Page(loja) / Of(item) - a página da loja, ou a do item; ou nil
	  AlbumRules.Look(página, itens) - { Have, All, Gold, Full, Golden, Percent }: coladas, de quantas, quantas com brilho (ouro ou arco-íris), se
	                                   fechou, se está toda brilhando e quantos por cento ela rende agora
	  AlbumRules.Bonus(itens)        - quantos por cento a mais cada item de vitrine paga na entrega (até Config.Album.Cap)
	  AlbumRules.Extra(valor, itens) - os dólares disso num item que vale `valor`
	  AlbumRules.Prize(página)       - o decodificador que ela dá, uma vez: "Comum", "Raro" ou "Epico"
	  AlbumRules.Took(save)          - as lojas que já deram o prêmio, só o que for de verdade: { [loja] = true }
	  AlbumRules.Waiting(itens, pegos) - as páginas fechadas com o prêmio esperando (o selo do menu é quantas são)
	  AlbumRules.Cover(itens)        - a capa: { Have, All, Full, Golden, Of, Percent } (figurinhas, páginas fechadas e o que o álbum rende)
	  AlbumRules.First(itens, pegos) - o número da página que chama: a do prêmio esperando, a que falta menos, ou a primeira que falta
	  AlbumRules.Build(troféus)      - monta as páginas de uma lista (o teste usa uma de mentira)
]]

local Config = require(script.Parent.Config)
local TrophyRules = require(script.Parent.TrophyRules)

local AlbumRules = {}

local C = Config.Album

export type Page = { Index: number, ShopId: string, Zone: number, Big: boolean, Items: { TrophyRules.Trophy } }
export type Look = { Have: number, All: number, Gold: number, Full: boolean, Golden: boolean, Percent: number }
export type Cover = { Have: number, All: number, Full: number, Golden: number, Of: number, Percent: number }
export type Took = { [string]: boolean }

function AlbumRules.Build(list: { TrophyRules.Trophy }): { Page }
	local pages: { Page } = {}
	local byShop: { [string]: Page } = {}
	for _, trophy in list do
		local page = byShop[trophy.ShopId]
		if not page then
			page = { Index = #pages + 1, ShopId = trophy.ShopId, Zone = trophy.Zone, Big = Config.Shops[trophy.ShopId] ~= nil, Items = {} }
			byShop[trophy.ShopId] = page
			table.insert(pages, page)
		end
		table.insert(page.Items, trophy)
	end
	table.sort(pages, function(a, b)
		if a.Zone ~= b.Zone then
			return a.Zone < b.Zone
		elseif a.Big ~= b.Big then
			return a.Big
		end
		return a.Items[1].Index < b.Items[1].Index
	end)
	for i, page in pages do
		page.Index = i
	end
	return pages
end

local pages = AlbumRules.Build(TrophyRules.List)
local byShop: { [string]: Page } = {}
for _, page in pages do
	byShop[page.ShopId] = page
end

AlbumRules.Pages = pages

function AlbumRules.Page(shopId: any): Page?
	return if type(shopId) == "string" then byShop[shopId] else nil
end

function AlbumRules.Of(item: any): Page?
	local trophy = TrophyRules.Of(item)
	return if trophy then byShop[trophy.ShopId] else nil
end

function AlbumRules.Look(page: Page, items: any): Look
	local have, gold = 0, 0
	for _, trophy in page.Items do
		local finish = TrophyRules.Held(items, trophy.Item)
		have += if finish > 0 then 1 else 0
		gold += if finish >= TrophyRules.Finish.Ouro then 1 else 0
	end
	local all = #page.Items
	local full, golden = have == all, gold == all
	local percent = (if not full then 0 elseif page.Big then C.Page.Big else C.Page.Small) + (if golden then C.Gold else 0)
	return { Have = have, All = all, Gold = gold, Full = full, Golden = golden, Percent = percent }
end

function AlbumRules.Cover(items: any): Cover
	local cover: Cover = { Have = 0, All = 0, Full = 0, Golden = 0, Of = #pages, Percent = 0 }
	for _, page in pages do
		local look = AlbumRules.Look(page, items)
		cover.Have += look.Have
		cover.All += look.All
		cover.Full += if look.Full then 1 else 0
		cover.Golden += if look.Golden then 1 else 0
		cover.Percent += look.Percent
	end
	cover.Percent = math.min(cover.Percent, C.Cap)
	return cover
end

function AlbumRules.Bonus(items: any): number
	return AlbumRules.Cover(items).Percent
end

function AlbumRules.Extra(value: any, items: any): number
	if type(value) ~= "number" or not (value > 0 and value < math.huge) then
		return 0
	end
	return math.floor(value * AlbumRules.Bonus(items) / 100)
end

function AlbumRules.Prize(page: Page): string
	local list = if page.Big then C.Prize.Big else C.Prize.Small
	return list[math.min(page.Zone, #list)]
end

function AlbumRules.Took(save: any): Took
	local took: Took = {}
	local kept = if type(save) == "table" then save.Took else nil
	if type(kept) == "table" then
		for _, page in pages do
			if kept[page.ShopId] == true then
				took[page.ShopId] = true
			end
		end
	end
	return took
end

function AlbumRules.Waiting(items: any, took: Took?): { Page }
	local list: { Page } = {}
	for _, page in pages do
		if not (took and took[page.ShopId]) and AlbumRules.Look(page, items).Full then
			table.insert(list, page)
		end
	end
	return list
end

function AlbumRules.First(items: any, took: Took?): number
	local waiting = AlbumRules.Waiting(items, took)[1]
	if waiting then
		return waiting.Index
	end
	local best: number?, left = nil, math.huge -- a mais adiantada
	local empty: number? = nil
	for _, page in pages do
		local look = AlbumRules.Look(page, items)
		if look.Have == 0 then
			empty = empty or page.Index
		elseif not look.Full and look.All - look.Have < left then
			best, left = page.Index, look.All - look.Have
		end
	end
	return best or empty or 1
end

return AlbumRules
