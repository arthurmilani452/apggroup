--[[
	MissionRules (ModuleScript em ReplicatedStorage > Shared)            ESTUDO: ainda não está ligado a nada no jogo
	As missões do dia e o cartão de 7 dias: as contas, sem serviços do Roblox (o Lune testa: missions_spec). cfg = Config.Missions; now =
	segundos Unix (os.time()); profile = a tabela do save.
	  MissionRules.Day(cfg, now) / NextAt(cfg, now)  -> o número do dia, e quando ele vira (meia-noite de Brasília, como o presente do Natal)
	  MissionRules.Zone(weapons)                     -> a zona mais longe que a pessoa já encara: a da loja mais cara com a arma sugerida na mão
	  MissionRules.Can(cfg, kind, profile, income)   -> dá para esta pessoa fazer? (a que não dá nunca é sorteada)
	  MissionRules.Goal(cfg, kind, profile)          -> quanto precisa fazer
	  MissionRules.Draw(cfg, day, profile, income)   -> as três do dia: { { Kind, Goal, Have = 0, Paid = false } ... }. A ordem dos tipos sai da
	                                                    data (igual para todo mundo); quem ainda não pode fazer uma recebe a seguinte da fila
	  MissionRules.Count(list, kind, amount)         -> soma o que o servidor viu; devolve os números das que acabaram de ficar prontas
	  MissionRules.Waiting(state)                    -> tem prêmio esperando? (State.Missions; o "!" do celular e a aba que abre primeiro)
	  MissionRules.Money(seconds, income)            -> o prêmio em dinheiro: tantos segundos da renda da máquina da pessoa
	  MissionRules.CanStamp(cfg, natal, state, now)  -> pode carimbar o cartão? Só depois do Natal, uma vez por dia (relógio que volta não vale)
	  MissionRules.Stamp(state, day)                 -> o cartão depois do carimbo de hoje: { Day, Stamp }. Faltar não zera; depois do 7 vem o 1
]]

local HeistBook = require(script.Parent.HeistBook)
local NatalRules = require(script.Parent.NatalRules)
local PurchaseRules = require(script.Parent.PurchaseRules)
local Rng = require(script.Parent.Rng)

local MissionRules = {}

export type Mission = { Kind: string, Goal: number, Have: number, Paid: boolean }
export type Card = { Day: number, Stamp: number }

local DAY = 86400
local RICH = { Wallet = math.huge, Parts = math.huge } -- para perguntar só o preço ao PurchaseRules

function MissionRules.Day(cfg: any, now: number): number
	return (now + cfg.UtcOffset * 3600) // DAY
end

function MissionRules.NextAt(cfg: any, now: number): number
	return (MissionRules.Day(cfg, now) + 1) * DAY - cfg.UtcOffset * 3600
end

function MissionRules.Zone(weapons: any): number
	local best = 1
	for _, heist in HeistBook.List() do
		if HeistBook.Ready(heist, weapons) then
			best = math.max(best, heist.Danger)
		end
	end
	return best
end

-- quanto paga o caixa da loja grande dessa zona
local function shopMoney(zone: number): number
	local money = 0
	for _, heist in HeistBook.List() do
		if heist.Danger == zone and not heist.Big then
			money = math.max(money, heist.Money)
		end
	end
	return money
end

-- o preço da melhoria mais barata que ainda falta na base, ou nil com tudo no máximo
function MissionRules.Cheapest(profile: any): number?
	local rich = setmetatable({}, { __index = function(_, key: any)
		local infinite = (RICH :: any)[key]
		return if infinite ~= nil then infinite else profile[key]
	end })
	local best: number? = nil
	for _, kind in { "House", "Fence", "Farm", "Treadmill", "Stamina" } do
		local ok, cost = PurchaseRules.Validate(rich, kind, nil)
		if ok and cost and (best == nil or cost.Money < best) then
			best = cost.Money
		end
	end
	return best
end

function MissionRules.Can(cfg: any, kind: string, profile: any, income: number): boolean
	local def = cfg.Kinds[kind]
	if def.Zone and MissionRules.Zone(profile.Weapons) < def.Zone then
		return false
	end
	if kind == "Melhorar" then
		-- só quando o dinheiro de hoje dá: o que a pessoa tem mais uns minutos de renda
		local cost = MissionRules.Cheapest(profile)
		return cost ~= nil and cost <= (profile.Wallet or 0) + (profile.Vault or 0) + cfg.UpgradeSeconds * income
	end
	return true
end

function MissionRules.Goal(cfg: any, kind: string, profile: any): number
	local def = cfg.Kinds[kind]
	return if def.Shops then def.Shops * shopMoney(MissionRules.Zone(profile.Weapons)) else def.Goal
end

function MissionRules.Draw(cfg: any, day: number, profile: any, income: number): { Mission }
	local queue = Rng.new(Rng.Hash("missoes#" .. day), 11):Shuffle(table.clone(cfg.Order))
	local list: { Mission } = {}
	local heists = 0
	for _, kind in queue do
		local heist = cfg.Kinds[kind].Heist == true
		if #list < cfg.PerDay and MissionRules.Can(cfg, kind, profile, income) and not (heist and heists >= cfg.MaxHeists) then
			heists += if heist then 1 else 0
			table.insert(list, { Kind = kind, Goal = MissionRules.Goal(cfg, kind, profile), Have = 0, Paid = false })
		end
	end
	return list
end

function MissionRules.Count(list: { Mission }, kind: string, amount: number): { number }
	local done = {}
	for i, m in list do
		if m.Kind == kind and m.Have < m.Goal and amount > 0 then
			m.Have = math.min(m.Goal, m.Have + amount)
			if m.Have >= m.Goal then
				table.insert(done, i)
			end
		end
	end
	return done
end

function MissionRules.Waiting(state: any): boolean
	if type(state) ~= "table" or type(state.List) ~= "table" then
		return false
	end
	for _, m in state.List do
		if m.Have >= m.Goal and not m.Paid then
			return true
		end
	end
	return state.Kit == "ready"
end

function MissionRules.Money(seconds: number, income: number): number
	return math.floor(seconds * income + 0.5)
end

---------------------------------------------------------------------
-- O cartão de 7 dias
---------------------------------------------------------------------

function MissionRules.CanStamp(cfg: any, natal: any, state: any, now: number): boolean
	if NatalRules.Active(natal, now) then
		return false -- no Natal o presente do dia é o do Ladrão Noel: nunca dois na tela
	end
	local last = if type(state) == "table" and type(state.Day) == "number" then state.Day else 0
	return MissionRules.Day(cfg, now) > last
end

function MissionRules.Stamp(state: any, day: number): Card
	local stamp = if type(state) == "table" and type(state.Stamp) == "number" then state.Stamp else 0
	return { Day = day, Stamp = if stamp >= 7 then 1 else stamp + 1 }
end

return MissionRules
