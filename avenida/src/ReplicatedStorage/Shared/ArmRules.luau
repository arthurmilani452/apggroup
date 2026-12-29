--!strict
--[[
	ArmRules: as ARMAS RARAS (Config.RareArms), sem Roblox (o Lune testa: arm_spec). São oito visuais, cada um de um lugar da avenida e para uma arma: só a cara dela
	muda; a força, o alcance e o preço são os de sempre. Saem na entrega dos malotes daquele lugar, com uma chance que cresce até ser certeza. Nunca se vendem.
	Quem sorteia e guarda é o servidor (Game/RareArms).
	  ArmRules.Clean(save)            { Own = { [id] = true }, On = { [arma] = id }, Miss = { [id] = entregas sem ele } } sem nada torto (sempre uma tabela nova). Um
	                                  visual que esta versão não conhece fica guardado (é dele para sempre)
	  ArmRules.Def(id)                a linha dele no Config, ou nil
	  ArmRules.From(lugar)            o visual que sai daquele lugar (o Id da loja), ou nil
	  ArmRules.Of(arma)               os visuais daquela arma, na ordem do Config
	  ArmRules.Chance(raridade, n)    a chance da n-ésima entrega seguida sem ele (0 a 1)
	  ArmRules.Counts(malote)         este malote pode trazer um?
	  ArmRules.Roll(save, lugar, r)   uma entrega: r = um número de 0 a 1 -> { Id, Won, Have, Need }, ou nil (dali não sai nenhum, ou já é dele). Já veste
	  ArmRules.Win(save, id)          é dela: guarda e já veste. Devolve o save
	  ArmRules.Wear(save, arma, id)   -> valeu?   id "" = a cara de sempre
	  ArmRules.Worn(save, arma)       a linha do que ela está usando agora, ou nil (sem criar tabela)
	  ArmRules.Number(id)             o número dele
	  ArmRules.Picture(ids, id, comum)  a figurinha dele (rara_<número>); sem visual, ou sem a figurinha enviada, a comum da arma. ids = o AssetIds
]]

local Config = require(script.Parent.Config)

local ArmRules = {}

export type Save = { Own: { [string]: boolean }, On: { [string]: string }, Miss: { [string]: number } }
export type News = { Id: string, Won: boolean, Have: number, Need: number, Buy: string? }

local C = Config.RareArms
local AT: { [string]: number } = {}
local FROM: { [string]: any } = {}
for i, def in C.List do
	AT[def.Id] = i
	FROM[def.Shop] = def
end

function ArmRules.Number(id: any): number?
	return if type(id) == "string" then AT[id] else nil
end

function ArmRules.Picture(ids: { [string]: string }, id: any, usual: string): string
	local i = ArmRules.Number(id)
	local rare = if i then ids["rara_" .. i] else nil
	return if rare and rare ~= "" then rare else ids[usual] or ""
end

function ArmRules.Def(id: any): any?
	local i = ArmRules.Number(id)
	return if i then C.List[i] else nil
end

function ArmRules.From(place: any): any?
	return if C.On and type(place) == "string" then FROM[place] else nil
end

function ArmRules.Of(weapon: string): { any }
	local list = {}
	for _, def in C.List do
		if def.Weapon == weapon then
			table.insert(list, def)
		end
	end
	return list
end

-- a mesma chance até a metade do caminho; dali em diante ela sobe até a certeza
function ArmRules.Chance(rarity: string, n: number): number
	local odds = C.Odds[rarity]
	local flat = odds.Sure * C.Flat
	if n >= odds.Sure then
		return 1
	elseif n <= flat then
		return odds.Chance
	end
	return odds.Chance + (1 - odds.Chance) * ((n - flat) / (odds.Sure - flat)) ^ 2
end

-- o que saiu de uma loja, inclusive o saco tomado de um ladrão rival; o troco de um item perdido na cadeia (Plain) já valeu quando ele saiu
function ArmRules.Counts(m: any): boolean
	return (m.Kind == "shop" or m.Kind == "loot") and (m.Plain ~= true or m.Rival ~= nil)
end

function ArmRules.Clean(raw: any): Save
	local box = if type(raw) == "table" then raw else {}
	local save: Save = { Own = {}, On = {}, Miss = {} }
	for id, own in if type(box.Own) == "table" then box.Own else {} do
		if type(id) == "string" and own == true then
			save.Own[id] = true
		end
	end
	for weapon, id in if type(box.On) == "table" then box.On else {} do
		local def = ArmRules.Def(id)
		if save.Own[id] and def and def.Weapon == weapon then
			save.On[weapon] = id
		end
	end
	for id, n in if type(box.Miss) == "table" then box.Miss else {} do
		if type(id) == "string" and type(n) == "number" and n == n and n > 0 and n < 1e6 and not save.Own[id] then
			save.Miss[id] = math.floor(n)
		end
	end
	return save
end

function ArmRules.Win(save: Save, id: any): Save
	local def = ArmRules.Def(id)
	if def then
		save.Own[def.Id], save.On[def.Weapon] = true, def.Id
		save.Miss[def.Id] = nil
	end
	return save
end

function ArmRules.Roll(save: Save, place: any, r: number): News?
	local def = ArmRules.From(place)
	if not def or save.Own[def.Id] then
		return nil
	end
	local n = (save.Miss[def.Id] or 0) + 1
	local won = r < ArmRules.Chance(def.Rarity, n)
	if won then
		ArmRules.Win(save, def.Id)
	else
		save.Miss[def.Id] = n
	end
	return { Id = def.Id, Won = won, Have = n, Need = C.Odds[def.Rarity].Sure }
end

function ArmRules.Wear(save: Save, weapon: any, id: any): boolean
	if id == "" and type(weapon) == "string" and #ArmRules.Of(weapon) > 0 then
		save.On[weapon] = nil
		return true
	end
	local def = ArmRules.Def(id)
	if not def or def.Weapon ~= weapon or not save.Own[def.Id] then
		return false
	end
	save.On[weapon] = def.Id
	return true
end

function ArmRules.Worn(raw: any, weapon: string): any?
	if not C.On or type(raw) ~= "table" or type(raw.On) ~= "table" or type(raw.Own) ~= "table" then
		return nil
	end
	local def = ArmRules.Def(raw.On[weapon])
	return if def and def.Weapon == weapon and raw.Own[def.Id] == true then def else nil
end

return ArmRules
