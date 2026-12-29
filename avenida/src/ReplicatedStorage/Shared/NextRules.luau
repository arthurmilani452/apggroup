--[[
	NextRules (ModuleScript em ReplicatedStorage > Shared): a conta da linha do PRÓXIMO PRÊMIO (StarterPlayerScripts/NextPrize), sem serviços do
	Roblox (o Lune testa: next_spec). Cada prêmio que a pessoa está juntando vira um papelzinho: quanto já tem, quanto precisa e em quantos segundos
	de JOGO ele sai, no passo em que ela joga. A linha mostra um só: o que sai primeiro. Aqui nada inventa pressa: só conta o que o servidor mandou.
	  NextRules.Pace(snap, voltas)     - o passo dela: Trip = os segundos de uma volta (rouba e leva para casa), Take = quanto ela traz por volta e
	                                     Rate = quantos $/s isso dá com a máquina. `voltas` = { { At, Money } }, as últimas entregas desta visita
	  NextRules.All(snap, passo, agora) - os prêmios de hoje: as missões e o kit delas, a próxima casa, máquina e esteira, a arma seguinte, a
	                                     prateleira da estante e o carimbo de amanhã. `snap` = o State do servidor; `agora` = o relógio dele (Unix)
	  NextRules.Mala(mala, agora, total?) - a mala da bancada (MalaRules.Next); `total` = o tempo inteiro dela, quando a tela viu chegar
	  NextRules.Closed(prêmio, snap)   - a prateleira que estava na linha fechou agora: o papelzinho dela, pronto; ou nil. (A lista já não a traz: o
	                                     próximo prêmio é outro. Mas quem juntou quer ver a barra cheia)
	  NextRules.Pick(lista, memória, agora, indo?) - qual aparece: segura o mesmo pelo menos Config.NextPrize.Hold s e só troca por um que saia bem
	                                     antes. O que ficou pronto e ninguém foi buscar dá a vez e volta depois. `memória` = uma tabela só dela, que
	                                     começa {}; `indo` = o Id do que a pessoa tocou e foi buscar: esse fica na linha até ela chegar
	  NextRules.Fill(prêmio)           - a barra, de 0 a 1
	  NextRules.Buy(snap, passo, preço, papelzinho) - completa o papelzinho de uma coisa que se compra: quanto falta, ou que é só ir pegar
	O papelzinho (Prize):
	  Id       quem é: enquanto for o mesmo, a linha não vira          Icon, Color   o desenho (AssetIds) e a cor da barra (UI.Colors)
	  Key      o texto, com {n}, {money}, {time} e {name}              N, Money, Time   os números dele
	  What     o nome do prêmio: { chave, número? }                    Have, Need    a barra
	  Seconds  em quanto tempo de jogo ele sai (0 = é só pegar)        Ready         a barra encheu
	  Go       aonde o toque leva quando está pronto: "Base" (o painel), "Vault", "Bench", "Shelf" e "Hatch" (o cofre, a bancada das malas, a estante e o alçapão),
	           "JunkShop", "Missions" ou um golpe do HeistBook. Com Tap = true o toque leva mesmo sem a barra cheia (o próximo tesouro)
]]

local Config = require(script.Parent.Config)
local HeistBook = require(script.Parent.HeistBook)
local LevelRules = require(script.Parent.LevelRules)
local MissionRules = require(script.Parent.MissionRules)
local NatalRules = require(script.Parent.NatalRules)
local ShopView = require(script.Parent.ShopView)
local SpeedGate = require(script.Parent.SpeedGate)
local TrophyRules = require(script.Parent.TrophyRules)

local NextRules = {}

export type Prize = {
	Id: string, Icon: string, Color: string, Key: string, N: number?, Money: number?, Time: number?, What: { any }?,
	Have: number, Need: number, Seconds: number, Ready: boolean?, Go: string?, Tap: boolean?, Plain: boolean?, -- Plain: sem barra
}
export type Pace = { Trip: number, Take: number, Rate: number }
export type Trip = { At: number, Money: number }
export type Memory = { Id: string?, Since: number?, Ready: number?, Rest: { [string]: number }? }

local C = Config.NextPrize
local DAY = 86400
-- o texto de cada missão: One quando falta uma, Many quando faltam mais
local MISSION: { [string]: { One: string, Many: string } } = {
	Caixas = { One = "NEXT_HEIST", Many = "NEXT_HEISTS" },
	Vitrine = { One = "NEXT_LOOT", Many = "NEXT_LOOTS" },
	Dinheiro = { One = "NEXT_BRING", Many = "NEXT_BRING" },
	Fuga = { One = "NEXT_ESCAPE", Many = "NEXT_ESCAPE" },
	Esteira = { One = "NEXT_RUN", Many = "NEXT_RUN" },
	Melhorar = { One = "NEXT_UPGRADE", Many = "NEXT_UPGRADE" },
}

local function number(value: any): number
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then value else 0
end

---------------------------------------------------------------------
-- O passo da pessoa
---------------------------------------------------------------------

-- a loja que mais paga entre as que a arma e as pernas dela encaram
local function shopOf(weapons: any, kmh: number): HeistBook.Heist
	local best: any = nil
	for _, heist in HeistBook.List() do
		if not heist.Big and HeistBook.Ready(heist, weapons, kmh) then
			best = heist
		end
	end
	return best
end

function NextRules.Pace(snap: any, trips: { Trip }): Pace
	local s = if type(snap) == "table" then snap else {}
	local shop = shopOf(s.Weapons, SpeedGate.Kmh(s))
	local trip, take = C.Trip + C.TripZone * (shop.Danger - 1), shop.Money * LevelRules.Loot(LevelRules.Level(s)) -- o que o golpe paga a ela
	local gaps, money = 0, 0
	for i, one in trips do
		money += one.Money
		if i > 1 then
			gaps += math.clamp(one.At - trips[i - 1].At, C.TripMin, C.TripMax)
		end
	end
	if #trips > 0 then
		take = money / #trips
	end
	if #trips > 1 then
		trip = gaps / (#trips - 1)
	end
	return { Trip = trip, Take = take, Rate = math.max(0.1, number(s.Income) + take / trip) }
end

---------------------------------------------------------------------
-- Os prêmios
---------------------------------------------------------------------

-- em quanto tempo a pessoa junta `price`: o que está no cofre da casa dela também conta
local function wait(snap: any, x: Pace, price: number): number
	return math.max(0, price - number(snap.Wallet) - number(snap.Vault)) / x.Rate
end

-- o que se compra. O número é o que falta na carteira, igual ao do painel; quando o cofre da casa já tem o resto, o recado é ir lá pegar
function NextRules.Buy(snap: any, x: Pace, price: number, prize: any): Prize
	local missing = price - number(snap.Wallet)
	prize.Have, prize.Need, prize.Seconds = math.clamp(number(snap.Wallet), 0, price), price, wait(snap, x, price)
	if missing <= 0 then
		prize.Key, prize.Ready, prize.Seconds = "NEXT_DONE", true, 0
	elseif missing <= number(snap.Vault) then
		prize.Key, prize.Ready, prize.Seconds, prize.Have = "NEXT_VAULT", true, C.Home, price
		prize.Icon, prize.Go = "cofre", "Vault"
	else
		prize.Key, prize.Money = "NEXT_MONEY", math.ceil(missing)
	end
	return prize
end

local function base(list: { Prize }, snap: any, x: Pace)
	local level, price = LevelRules.Next(LevelRules.Level(snap)) -- o próximo nível da base: um botão sobe tudo
	if level and price then
		table.insert(list, NextRules.Buy(snap, x, price, { Id = "Level" .. level, Icon = "casa", Color = "Blue", What = { "BASE_ROW_Level", level }, Go = "Base" }))
	end
end

-- a primeira que falta. A que pede planta só entra com a planta na mão: antes disso não há como dizer quando ela sai
local function weapon(list: { Prize }, snap: any, x: Pace)
	local own = if type(snap.Weapons) == "table" then snap.Weapons else {}
	local plans = if type(snap.Blueprints) == "table" then snap.Blueprints else {}
	for _, id in ShopView.Weapons() do
		local def = Config.Weapons[id]
		if number(own[id]) == 0 and def.Price > 0 and not (def.Blueprint and not plans[id]) then
			table.insert(list, NextRules.Buy(snap, x, def.Price, { Id = id, Icon = ShopView.WeaponIcons[id], Color = "Red", What = { "WEAPON_" .. id }, Go = "JunkShop" }))
			return
		end
	end
end

local function missions(list: { Prize }, snap: any, x: Pace)
	local state = snap.Missions
	local loot = LevelRules.Loot(LevelRules.Level(snap))
	local take = x.Take / loot -- a missão de levar dinheiro conta em preço de loja, sem o nível da base (Game/Carry); o que falta se escreve no dinheiro dela
	if type(state) ~= "table" or type(state.List) ~= "table" then
		return
	end
	for _, m in state.List do
		local goal, have = number(m.Goal), number(m.Have)
		local left = goal - have
		local kind = Config.Missions.Kinds[m.Kind]
		local prize: any = {
			Id = m.Kind, Icon = if kind then kind.Art or m.Icon or kind.Icon else "celular", Color = "Orange", Have = have, Need = math.max(1, goal), N = left, Go = "Missions",
		}
		if left <= 0 then
			prize.Key, prize.Ready, prize.Seconds, prize.What = "NEXT_DONE", true, 0, { "NEXT_MISSION", number(m.Money) }
		else
			local text = MISSION[m.Kind]
			prize.Key = if text then (if left == 1 then text.One else text.Many) else "NEXT_OTHER"
			if m.Kind == "Dinheiro" then
				prize.Money, prize.Seconds = left * loot, math.ceil(left / math.max(1, take)) * x.Trip
			elseif m.Kind == "Esteira" then
				prize.Seconds = left + C.Home
			elseif m.Kind == "Fuga" then
				prize.Seconds = C.Escape * x.Trip
			elseif m.Kind == "Melhorar" then
				prize.Seconds = wait(snap, x, MissionRules.Cheapest(snap) or 0) + C.Home
			else
				prize.Seconds = left * x.Trip
				prize.What = if text then nil else { "MISSION_NAME_" .. tostring(m.Kind) }
			end
		end
		if m.Paid ~= true then
			table.insert(list, prize)
		end
	end
	if state.Kit == "ready" then
		table.insert(list, { Id = "Kit", Icon = "presente", Color = "Orange", Key = "NEXT_DONE", What = { "MISSIONS_KIT_NAME" }, Have = 1, Need = 1, Seconds = 0, Ready = true, Go = "Missions" })
	end
end

-- a prateleira que fecha primeiro, entre as zonas que a arma e as pernas dela encaram. O item trancado (Lendário) custa mais voltas
local function shelf(list: { Prize }, snap: any, x: Pace)
	if type(snap.Trophies) ~= "string" then
		return
	end
	local items, paid = TrophyRules.Decode(snap.Trophies), TrophyRules.Paid(snap.Trophies)
	local best: Prize? = nil
	for zone = 1, math.min(MissionRules.Zone(snap.Weapons, SpeedGate.Kmh(snap)), #Config.Trophies.Prize) do
		local all, left, seconds = TrophyRules.Asked(zone), 0, 0 -- só as peças que o prêmio pede
		for _, trophy in all do
			if not items[trophy.Item] then
				left += 1
				seconds += x.Trip * (if trophy.Rarity == "Lendario" then C.Locked else 1)
			end
		end
		-- a que já pagou não dá mais nada: as peças novas dela ficam para a coleção
		if left > 0 and not TrophyRules.Closed(items, paid, zone) and (best == nil or seconds < best.Seconds) then
			best = {
				Id = "Shelf" .. zone, Icon = "vitrine", Color = "Gold", Key = if left == 1 then "NEXT_SHELF" else "NEXT_SHELFS", N = left, What = { "NEXT_SHELF_" .. zone },
				Have = #all - left, Need = #all, Seconds = seconds,
			}
		end
	end
	if best then
		table.insert(list, best)
	end
end

function NextRules.Closed(prize: Prize?, snap: any): Prize?
	local zone = if prize then tonumber(string.match(prize.Id, "^Shelf(%d+)$")) else nil
	if not (prize and zone and type(snap) == "table" and type(snap.Trophies) == "string") or not TrophyRules.Closed(TrophyRules.Decode(snap.Trophies), TrophyRules.Paid(snap.Trophies), zone) then
		return nil
	end
	return {
		Id = prize.Id, Icon = prize.Icon, Color = prize.Color, Key = "NEXT_DONE", What = prize.What, Have = prize.Need, Need = prize.Need, Seconds = 0, Ready = true, Go = "Shelf",
	}
end

-- o carimbo de amanhã: longe, é o que sobra quando não há nada mais perto. No Natal o cartão não corre, e o de hoje abre sozinho (Missions)
local function card(list: { Prize }, snap: any, now: number)
	local state = snap.Missions
	local left = if type(state) == "table" then number(state.Left) else 0
	if left > 0 and snap.Card == nil and not NatalRules.Active(Config.Natal, now) then
		table.insert(list, { Id = "Card", Icon = "medalha_1", Color = "Pink", Key = "NEXT_CARD", Time = left, Have = math.max(0, DAY - left), Need = DAY, Seconds = left })
	end
end

function NextRules.All(snap: any, x: Pace, now: number): { Prize }
	local list: { Prize } = {}
	if type(snap) == "table" and type(snap.Wallet) == "number" then
		missions(list, snap, x)
		base(list, snap, x)
		weapon(list, snap, x)
		shelf(list, snap, x)
		card(list, snap, now)
	end
	return list
end

function NextRules.Mala(mala: { Slot: number, Kind: string, Ready: number }?, now: number, total: number?): Prize?
	if not mala then
		return nil
	end
	local whole = math.max(1, total or Config.Malas.Kinds[mala.Kind].Time)
	local left = math.clamp(mala.Ready - now, 0, math.max(whole, mala.Ready - now))
	local prize: any = { Id = "Mala" .. mala.Slot .. mala.Ready, Icon = "mala_" .. string.lower(mala.Kind), Color = "Purple", Need = whole, Have = math.max(0, whole - left), Seconds = left, Go = "Bench" }
	if left <= 0 then
		prize.Key, prize.What, prize.Ready = "NEXT_DONE", { "MALA_NAME_" .. mala.Kind }, true
	else
		prize.Key, prize.Time = "NEXT_MALA", left
	end
	return prize
end

---------------------------------------------------------------------
-- Qual aparece
---------------------------------------------------------------------

function NextRules.Fill(prize: any): number
	return if number(prize.Need) > 0 then math.clamp(number(prize.Have) / prize.Need, 0, 1) else 0
end

function NextRules.Pick(list: { Prize }, memory: Memory, now: number, going: string?): Prize?
	local rest = memory.Rest or {}
	memory.Rest = rest
	local current: Prize?, best: Prize?, any: Prize? = nil, nil, nil
	for _, prize in list do
		if prize.Id == memory.Id then
			current = prize
		end
	end
	if current and current.Id == going then
		memory.Since, memory.Ready, rest[current.Id] = now, now, nil -- o tempo dele só corre depois que ela chegar
		return current
	end
	if current and current.Ready then
		memory.Ready = memory.Ready or now
		if now - (memory.Ready :: number) >= C.Stay then
			rest[current.Id] = now + C.Rest -- ninguém foi buscar: dá a vez, sem gritar
		end
	else
		memory.Ready = nil
	end
	for _, prize in list do
		any = if any == nil or prize.Seconds < any.Seconds then prize else any
		if (rest[prize.Id] or 0) <= now and (best == nil or prize.Seconds < best.Seconds) then
			best = prize
		end
	end
	local pick: Prize? = current
	if current == nil then
		pick = best or any
	elseif best and best.Id ~= current.Id then
		local tired = (rest[current.Id] or 0) > now
		local held = now - (memory.Since or 0) >= C.Hold
		if tired or (held and best.Seconds < current.Seconds * C.Nearer and current.Seconds - best.Seconds >= C.Less) then
			pick = best
		end
	end
	if pick and pick.Id ~= memory.Id then
		memory.Id, memory.Since, memory.Ready = pick.Id, now, if pick.Ready then now else nil
	end
	return pick
end

return NextRules
