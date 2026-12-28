--[[
	TrophyRules: a estante de troféus (Config.Trophies), sem Roblox (o Lune testa). Cada item de vitrine que a pessoa entrega pela primeira vez
	fica na estante da base dela. São os itens do LootSpots e do SmallLootSpots, uma prateleira por zona: a loja grande e depois as lojinhas. A do
	Centro Financeiro são três moedas pregadas do lado da estante (Config.Trophies.Side).
	  TrophyRules.List                          - todos, na ordem da estante: { Index, Zone, Place, ShopId, Item, Rarity, Model, Icon? }. Primeiro os
	                                              41 da folha de desenhos (toy_trofeus), na ordem dela; no fim os das lojas que vieram depois
	                                              (Config.Trophies.Later), que têm desenho próprio: Icon = item_<nome>
	  TrophyRules.Zone(zona)                    - os da prateleira
	  TrophyRules.Held(itens, item)             - o que está guardado de um item: 0 (falta), 1 normal, 2 ouro, 3 arco-íris
	  TrophyRules.Of(item)                      - o troféu do item, ou nil (item que não é de vitrine)
	  TrophyRules.Spot(troféu)                  - onde ele fica: x, z (studs, no meio da estante), se é a fila de trás (no degrau) e a altura do pé dele
	  TrophyRules.Add(itens, item, acabamento)  - põe no save; devolve "novo", "melhor" (acabamento mais raro que o que estava lá) ou nil
	  TrophyRules.Encode(itens, pagas?) / Decode(texto) - um algarismo por troféu, na ordem da lista: 0 falta, 1 normal, 2 ouro, 3 arco-íris; e
	                                              depois um por zona: 1 = o prêmio dela já foi pago
	  TrophyRules.Paid(texto)                   - as zonas que já pagaram o prêmio, do jeito do save: { ["1"] = true }
	  TrophyRules.Count(itens, zona?)           - quantos tem (na zona, ou em tudo)
	  TrophyRules.Done(itens, zona?)            - a prateleira (ou a estante) está completa?
	  TrophyRules.Asked(zona)                   - os que a zona pede para pagar o prêmio: os que já estavam nela antes das lojas de Later (a meta de
	                                              quem estava no meio não foge, e se o jogo voltar de versão ninguém fica com ela completa e sem o
	                                              prêmio). A zona que só tem loja nova pede todos
	  TrophyRules.Left(itens, zona)             - quantos desses faltam (0 = o prêmio é da pessoa)
	  TrophyRules.Closed(itens, pagas, zona?)   - ela está fechada (o enfeite; sem zona, a estante de ouro: as cinco prateleiras)? Quem já ganhou o
	                                              prêmio de uma zona fica com ela fechada para sempre: loja nova não tira o enfeite de ninguém
	  TrophyRules.Sign(texto, minha?)           - o que a plaquinha da estante diz: a chave do Strings e os números dela. A estante de ouro diz que está
	                                              completa, mesmo com as peças das lojas novas por achar
	  TrophyRules.Worth(troféu, acabamento?)    - quanto ele vale na entrega (o dourado e o arco-íris valem mais: Config.Loot.Shine)
	  TrophyRules.Top(texto ou itens, n)        - os n que mais valem de uma pessoa, do mais caro para o mais barato: { Trophy, Finish, Worth }
	  TrophyRules.At()                          - onde a estante fica no terreno: x, y, z (studs) e o giro (graus). Com Config.Home.On, no salão da
	                                              casa por dentro (Shared/HomeLayout); desligado, na rua, à direita da porta (Config.Trophies.At)
	O save guarda pelo NOME do item: loja nova ou ordem nova não estraga a estante de ninguém.
]]

local Config = require(script.Parent.Config)
local HomeLayout = require(script.Parent.HomeLayout)
local LootRules = require(script.Parent.LootRules)
local LootSpots = require(script.Parent.LootSpots)
local ShopBook = require(script.Parent.ShopBook)
local SmallLootSpots = require(script.Parent.SmallLootSpots)

local TrophyRules = {}

export type Trophy = { Index: number, Zone: number, Place: number, ShopId: string, Item: string, Rarity: string, Model: string, Icon: string? }
export type Items = { [string]: number }
export type Best = { Trophy: Trophy, Finish: number, Worth: number }

TrophyRules.Finish = { Ouro = 2, ArcoIris = 3 } -- o acabamento que o item pode trazer (o resto é o normal, 1)
TrophyRules.Best = 3
local SHINE = (Config.Loot :: any).Shine or { Cap = 36, Ouro = { Times = 2.5 }, ArcoIris = { Times = 6 } } -- sem os itens dourados no Config, os mesmos números

local RANK = { Lendario = 1, Epico = 2, Raro = 3, Comum = 4 }
-- os lugares da prateleira, do mais raro para o mais comum: a fila de trás fica no degrau, entre os da frente. São treze; a zona mais cheia usa doze
local STEP = 0.93
local SPOTS = {
	{ -0.5 * STEP, true }, { 0.5 * STEP, true }, { -1.5 * STEP, true }, { 1.5 * STEP, true }, { -2.5 * STEP, true }, { 2.5 * STEP, true },
	{ 0, false }, { -STEP, false }, { STEP, false }, { -2 * STEP, false }, { 2 * STEP, false }, { -3 * STEP, false }, { 3 * STEP, false },
}

local list: { Trophy } = {}
local zones: { { Trophy } } = {}
local asked: { { Trophy } } = {}
local byItem: { [string]: Trophy } = {}

do
	local found: { any } = {}
	for source, spots in { LootSpots :: any, SmallLootSpots :: any } do
		for _, spot in spots do
			local shop = ShopBook.Find(spot.ShopId)
			table.insert(found, {
				Zone = shop.Zone, Source = source, Slot = spot.Slot, ShopId = spot.ShopId, Item = spot.Item, Rarity = spot.Rarity,
				Later = if table.find(Config.Trophies.Later, spot.ShopId) then 1 else 0,
			})
		end
	end
	table.sort(found, function(a, b)
		if a.Later ~= b.Later then
			return a.Later < b.Later
		elseif a.Zone ~= b.Zone then
			return a.Zone < b.Zone
		elseif a.Source ~= b.Source then
			return a.Source < b.Source
		end
		return a.Slot < b.Slot
	end)
	for i, one in found do
		local trophy: Trophy = { Index = i, Zone = one.Zone, Place = 0, ShopId = one.ShopId, Item = one.Item, Rarity = one.Rarity, Model = ShopBook.ItemModel(one.ShopId, one.Item) }
		if one.Later > 0 then
			trophy.Icon = "item_" .. string.lower((string.gsub(one.Item, "(%l)(%u)", "%1_%2"))) -- AquarioBravo: item_aquario_bravo
		end
		zones[one.Zone] = zones[one.Zone] or {}
		table.insert(list, trophy)
		table.insert(zones[one.Zone], trophy)
		byItem[one.Item] = trophy
	end
	for _, shelf in zones do
		local order = table.clone(shelf)
		table.sort(order, function(a, b)
			local ra, rb = RANK[a.Rarity], RANK[b.Rarity]
			return if ra == rb then a.Index < b.Index else ra < rb
		end)
		for place, trophy in order do
			trophy.Place = place
		end
	end
	for zone, shelf in zones do
		local old = {}
		for _, trophy in shelf do
			if not trophy.Icon then -- com desenho próprio são as das lojas novas
				table.insert(old, trophy)
			end
		end
		asked[zone] = if #old > 0 then old else shelf
	end
end

TrophyRules.List = list
TrophyRules.Zones = #zones

function TrophyRules.Zone(zone: number): { Trophy }
	return zones[zone] or {}
end

function TrophyRules.Asked(zone: number): { Trophy }
	return asked[zone] or {}
end

function TrophyRules.Of(item: any): Trophy?
	return if type(item) == "string" then byItem[item] else nil
end

function TrophyRules.Spot(trophy: Trophy): (number, number, boolean, number)
	local S = Config.Trophies
	if not S.Tops[trophy.Zone] then -- a do Centro Financeiro: uma moeda para cada um, do lado
		return S.Side.X, S.Side.Z, false, S.Side.Tops[trophy.Place]
	end
	local spot = SPOTS[trophy.Place]
	local back = spot[2] :: boolean
	return spot[1] :: number, if back then S.Back else S.Front, back, S.Tops[trophy.Zone] + (if back then S.Step else 0)
end

-- o que está guardado de um item: 0 (falta) a 3; o que não for isso conta como falta
local function held(items: any, item: string): number
	local value = if type(items) == "table" then items[item] else nil
	return if type(value) == "number" and value >= 1 and value <= TrophyRules.Best then math.floor(value) else 0
end

TrophyRules.Held = held -- o álbum (Shared/AlbumRules) lê do mesmo jeito

function TrophyRules.Add(items: Items, item: any, shine: any): string?
	local trophy = TrophyRules.Of(item)
	if not trophy then
		return nil
	end
	local had, now = held(items, trophy.Item), if type(shine) == "string" then TrophyRules.Finish[shine] or 1 else 1
	if now <= had then
		return nil
	end
	items[trophy.Item] = now
	return if had == 0 then "novo" else "melhor"
end

local function paidFor(paid: any, zone: number): boolean
	return type(paid) == "table" and paid[tostring(zone)] == true
end

function TrophyRules.Encode(items: any, paid: any?): string
	local out = table.create(#list + #zones)
	for i, trophy in list do
		out[i] = tostring(held(items, trophy.Item))
	end
	for zone = 1, #zones do
		table.insert(out, if paidFor(paid, zone) then "1" else "0")
	end
	return table.concat(out)
end

function TrophyRules.Decode(text: any): Items
	local items: Items = {}
	if type(text) == "string" then
		for i, trophy in list do
			local value = tonumber(string.sub(text, i, i))
			if value and value >= 1 and value <= TrophyRules.Best then
				items[trophy.Item] = value
			end
		end
	end
	return items
end

function TrophyRules.Paid(text: any): { [string]: boolean }
	local paid: { [string]: boolean } = {}
	for zone = 1, #zones do
		if type(text) == "string" and string.sub(text, #list + zone, #list + zone) == "1" then
			paid[tostring(zone)] = true
		end
	end
	return paid
end

function TrophyRules.Count(items: any, zone: number?): number
	local n = 0
	for _, trophy in if zone then TrophyRules.Zone(zone) else list do
		if held(items, trophy.Item) > 0 then
			n += 1
		end
	end
	return n
end

function TrophyRules.Done(items: any, zone: number?): boolean
	local all = #(if zone then TrophyRules.Zone(zone) else list)
	return all > 0 and TrophyRules.Count(items, zone) == all
end

function TrophyRules.Left(items: any, zone: number): number
	local n = 0
	for _, trophy in TrophyRules.Asked(zone) do
		n += if held(items, trophy.Item) > 0 then 0 else 1
	end
	return n
end

function TrophyRules.Closed(items: any, paid: any, zone: number?): boolean
	if zone then
		return paidFor(paid, zone) or TrophyRules.Done(items, zone)
	end
	for shelf = 1, #Config.Trophies.Tops do
		if not TrophyRules.Closed(items, paid, shelf) then
			return false
		end
	end
	return true
end

function TrophyRules.Sign(text: any, mine: boolean?): (string, { [string]: any })
	local items = TrophyRules.Decode(text)
	local n = TrophyRules.Count(items)
	local key = if n >= #list or TrophyRules.Closed(items, TrophyRules.Paid(text)) then "SHELF_COUNT_ALL" elseif mine then "SHELF_COUNT_MINE" else "SHELF_COUNT"
	return key, { n = n, all = #list }
end

function TrophyRules.Worth(trophy: Trophy, finish: number?): number
	local shop = ShopBook.Find(trophy.ShopId)
	local value = LootRules.Value(shop.Money, trophy.Rarity)
	for name, level in TrophyRules.Finish do
		if finish == level then
			return math.floor(math.min(value * SHINE[name].Times, shop.Money * SHINE.Cap))
		end
	end
	return value
end

function TrophyRules.Top(from: any, n: number): { Best }
	local items = if type(from) == "string" then TrophyRules.Decode(from) else from
	local best: { Best } = {}
	for _, trophy in list do
		local finish = held(items, trophy.Item)
		if finish > 0 then
			table.insert(best, { Trophy = trophy, Finish = finish, Worth = TrophyRules.Worth(trophy, finish) })
		end
	end
	table.sort(best, function(a, b)
		if a.Worth ~= b.Worth then
			return a.Worth > b.Worth
		elseif a.Finish ~= b.Finish then
			return a.Finish > b.Finish
		end
		return a.Trophy.Index > b.Trophy.Index -- empate: o da zona mais longe
	end)
	return table.move(best, 1, math.min(n, #best), 1, {})
end

function TrophyRules.At(): (number, number, number, number)
	if Config.Home.On then
		local spot = HomeLayout.Shelf
		return spot.X, HomeLayout.Up, HomeLayout.DoorZ + spot.Z, spot.Yaw
	end
	return Config.Trophies.At[1], 0, Config.Trophies.At[2], 0
end

return TrophyRules
