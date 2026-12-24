--[[
	OfferRules (ModuleScript em ReplicatedStorage > Shared)
	A oferta na hora certa (StoreOffer): quando pode aparecer e o que oferecer, sem serviços do Roblox (o Lune testa: offer_spec).
	cfg = Config.Store; own = { [chave] = true } (o StoreRules.State.Own); now = segundos de um relógio que só anda.
	  OfferRules.New(now)                          -> a memória desta entrada: { Began, Last?, Shown, Count, Sum }
	  OfferRules.Delivered(cfg, memory, amount)    -> guarda a entrega; true se foi "boa" (Rich vezes a média das outras, depois de Deliveries)
	  OfferRules.Wants(cfg, own, key)              -> esse item está à venda e ainda serve para ele?
	  OfferRules.Pick(cfg, memory, own, moment, now, skip?) -> a chave a oferecer, ou nil. skip = { [chave] = true }: agora não
	  OfferRules.Show(memory, key, now)            -> apareceu: conta o respiro (Every) e as vezes do item (PerItem)
	  OfferRules.Calm(t)                           -> dá para mostrar agora? Nunca em perseguição, com o malote, caído, escondido, em cena, com um painel aberto ou no tutorial
	  OfferRules.For(cfg, key)                     -> o que se compra quando a pessoa prova `key` (a dança do VIP vem no VIP)
]]

local StoreRules = require(script.Parent.StoreRules)

local OfferRules = {}

export type Memory = { Began: number, Last: number?, Shown: { [string]: number }, Count: number, Sum: number }

local BUSY = { "Chased", "Carrying", "Knocked", "Hidden", "Scene", "Panel", "Tutorial", "Dead", "Trying" }

function OfferRules.New(now: number): Memory
	return { Began = now, Last = nil, Shown = {}, Count = 0, Sum = 0 }
end

function OfferRules.Delivered(cfg: any, memory: Memory, amount: any): boolean
	if type(amount) ~= "number" or amount ~= amount or amount <= 0 then
		return false
	end
	local good = memory.Count >= cfg.Offer.Deliveries and amount >= memory.Sum / memory.Count * cfg.Offer.Rich
	memory.Count += 1
	memory.Sum += amount
	return good
end

function OfferRules.Wants(cfg: any, own: { [string]: boolean }, key: string): boolean
	for _, member in cfg.Groups[key] or {} do
		if StoreRules.ForSale(cfg, member) and not StoreRules.Useless(cfg, own, member) then
			return true
		end
	end
	local item = cfg.Items[key]
	return item ~= nil and StoreRules.ForSale(cfg, key) and (item.Kind == "Product" or not StoreRules.Useless(cfg, own, key))
end

function OfferRules.Pick(cfg: any, memory: Memory, own: { [string]: boolean }, moment: string, now: number, skip: { [string]: boolean }?): string?
	local offer = cfg.Offer
	if now - memory.Began < offer.First or memory.Last and now - memory.Last < offer.Every then
		return nil
	end
	local best: string?, least: number = nil, offer.PerItem
	for _, key in offer.Moments[moment] or {} do
		local shown = memory.Shown[key] or 0
		if shown < least and not (skip and skip[key]) and OfferRules.Wants(cfg, own, key) then
			best, least = key, shown -- o menos visto; empatados, o primeiro da lista
		end
	end
	return best
end

function OfferRules.Show(memory: Memory, key: string, now: number)
	memory.Last = now
	memory.Shown[key] = (memory.Shown[key] or 0) + 1
end

function OfferRules.Calm(t: { [string]: any }): boolean
	for _, name in BUSY do
		if t[name] then
			return false
		end
	end
	return true
end

function OfferRules.For(cfg: any, key: string): string
	if cfg.Items[key] and cfg.Items[key].Kind == "Gift" then
		for from, item in cfg.Items do
			if item.Gives and table.find(item.Gives, key) then
				return from
			end
		end
	end
	return key
end

return OfferRules
