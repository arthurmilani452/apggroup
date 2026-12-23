--[[
	LootRules: os itens das vitrines por raridade (parte D, Task 4). Puro: sem serviços do Roblox (o Lune testa; o Loot do servidor usa).
	- Cada item sai uma vez por rodada (a do ShopStock) e tem estoque próprio: não gasta os roubos de caixa da loja.
	- O Lendário de cada loja só existe na rodada em que sai nos Config.Loot.LegendaryChance (20%): o sorteio é determinístico
	  por rodada e loja (Shared/Rng), então o servidor e o teste chegam ao mesmo resultado.
	  LootRules.Hold(rarity): number                       quanto segurar E (s)
	  LootRules.Value(shopMoney, rarity): number           o que o item vale na entrega: floor(dinheiro da loja x multiplicador)
	  LootRules.Roll(index, shopId): boolean               o Lendário da loja sai nesta rodada?
	  LootRules.New(index, spots): State                   o estado de uma rodada: tudo na vitrine, menos o Lendário que não saiu
	  LootRules.IsLive(state, shopId, slot): boolean       o item está na vitrine (não foi pego e, se Lendário, saiu)
	  LootRules.CanTake(state, shopId, slot): boolean
	  LootRules.Take(state, shopId, slot): boolean         marca como pego e devolve true; já pego ou ausente, false
	LootRules.Restore(state, shopId, slot, round): boolean  a polícia devolve o item: só na rodada dele e com ele pego (true)
]]

local Config = require(script.Parent.Config)
local Rng = require(script.Parent.Rng)

local LootRules = {}

export type Spot = { ShopId: string, Slot: number, Rarity: string, Item: string }
export type State = {
	Index: number,
	Legendary: { [string]: boolean }, -- por loja que tem Lendário: ele saiu nesta rodada?
	Rarity: { [string]: string }, -- "<loja>:<lugar>" -> raridade
	Taken: { [string]: boolean },
}

function LootRules.Hold(rarity: string): number
	return Config.Loot.Hold[rarity]
end

function LootRules.Value(shopMoney: number, rarity: string): number
	return math.floor(shopMoney * Config.Loot.Value[rarity])
end

function LootRules.Roll(index: number, shopId: string): boolean
	return Rng.new(Rng.Hash(shopId .. "#" .. index), 7):Chance(Config.Loot.LegendaryChance)
end

local function keyOf(shopId: string, slot: number): string
	return shopId .. ":" .. slot
end

function LootRules.New(index: number, spots: { Spot }): State
	local state: State = { Index = index, Legendary = {}, Rarity = {}, Taken = {} }
	for _, spot in spots do
		state.Rarity[keyOf(spot.ShopId, spot.Slot)] = spot.Rarity
		if spot.Rarity == "Lendario" and state.Legendary[spot.ShopId] == nil then -- loja sem lugar de Lendário (as lojinhas) não sorteia
			state.Legendary[spot.ShopId] = LootRules.Roll(index, spot.ShopId)
		end
	end
	return state
end

function LootRules.IsLive(state: State, shopId: string, slot: number): boolean
	local key = keyOf(shopId, slot)
	local rarity = state.Rarity[key]
	if rarity == nil or state.Taken[key] then
		return false
	end
	return rarity ~= "Lendario" or state.Legendary[shopId] == true
end

function LootRules.CanTake(state: State, shopId: string, slot: number): boolean
	return LootRules.IsLive(state, shopId, slot)
end

function LootRules.Take(state: State, shopId: string, slot: number): boolean
	if not LootRules.IsLive(state, shopId, slot) then
		return false
	end
	state.Taken[keyOf(shopId, slot)] = true
	return true
end

-- o item volta para a vitrine (Taken = false) só se a rodada do registro é a do estado, ele existe, está pego e (o Lendário)
-- saiu nesta rodada. Rodada virada: a vitrine já voltou cheia, o item só some.
function LootRules.Restore(state: State, shopId: string, slot: number, round: number?): boolean
	local key = keyOf(shopId, slot)
	local rarity = state.Rarity[key]
	if round ~= state.Index or rarity == nil or state.Taken[key] ~= true then
		return false
	end
	if rarity == "Lendario" and state.Legendary[shopId] ~= true then
		return false
	end
	state.Taken[key] = nil
	return true
end

return LootRules
