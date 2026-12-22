--[[
	HeistBook (ModuleScript em ReplicatedStorage > Shared)
	A lista de golpes que o celular mostra, montada do Config (lojas abertas e golpes grandes). Só conta e ordena, sem serviços do Roblox
	(testada no Lune). Quem decide se um roubo vale é sempre o servidor.
	  HeistBook.List()            - os golpes, do que paga menos ao que paga mais: { Id, Big, Money, Danger, Weapon, Icon, At }
	  HeistBook.Find(id)          - um deles, ou nil
	  HeistBook.State(golpe, x)   - "open" | "closed" (sem estoque na rodada) | "wait" (reabre só para mim) | "busy" (tem gente), quantos
	                                segundos faltam (ou nil) e quanto resta na loja (ou nil). x = { Now, Stock, Closed, RoundEndsAt,
	                                Cooldown, HeldBy, UserId }: o que a tela já sabe; faltando notícia, conta como aberto
	  HeistBook.Ready(golpe, armas) - tem a arma sugerida, ou uma melhor?
	  HeistBook.Pick(armas, aberto) - a sugestão: o que paga mais entre os abertos para a arma que a pessoa tem
]]
local Config = require(script.Parent.Config)

export type Heist = { Id: string, Big: boolean, Money: number, Danger: number, Weapon: string, Icon: string, At: { X: number, Z: number } }

local HeistBook = {}

local ICONS = { Pastelaria = "pastelaria", Quiosque = "quiosque", Posto = "posto", Eletronicos = "eletronicos", Joalheria = "joalheria", MuseuSol = "museu" }
local R = Config.Route

local list: { Heist } = {}
local byId: { [string]: Heist } = {}
for _, big in { false, true } do
	for id, def: any in if big then Config.BigHeists else Config.Shops :: any do
		if big or def.Enabled then
			local heist: Heist = {
				Id = id,
				Big = big,
				Money = def.Money,
				Danger = math.clamp(def.Zone, 1, Config.Stars.Max),
				Weapon = def.Weapon,
				Icon = ICONS[id] or "malote",
				At = { X = def.Start + R.ShopX, Z = def.Side * R.ShopZ },
			}
			table.insert(list, heist)
			byId[id] = heist
		end
	end
end
table.sort(list, function(a, b)
	return a.Money < b.Money
end)

function HeistBook.List(): { Heist }
	return list
end

function HeistBook.Find(id: any): Heist?
	return byId[id]
end

function HeistBook.State(heist: Heist, x: { [string]: any }): (string, number?, number?)
	local mine = (tonumber(x.Cooldown) or 0) - x.Now
	if heist.Big then
		if mine > 0 then
			return "wait", mine, nil
		end
		local held = tonumber(x.HeldBy) or 0
		return if held ~= 0 and held ~= x.UserId then "busy" else "open", nil, nil
	end
	if x.Closed == true or x.Stock == 0 then
		return "closed", math.max((tonumber(x.RoundEndsAt) or x.Now) - x.Now, mine, 0), 0
	end
	if mine > 0 then
		return "wait", mine, x.Stock
	end
	return "open", nil, x.Stock
end

local function best(weapons: any): number
	local index = 1
	for id, level in if type(weapons) == "table" then weapons else {} do
		local def = Config.Weapons[id]
		if def and (tonumber(level) or 0) > 0 then
			index = math.max(index, def.Index)
		end
	end
	return index
end

function HeistBook.Ready(heist: Heist, weapons: any): boolean
	return best(weapons) >= Config.Weapons[heist.Weapon].Index
end

function HeistBook.Pick(weapons: any, open: (Heist) -> boolean): Heist?
	for i = #list, 1, -1 do
		if HeistBook.Ready(list[i], weapons) and open(list[i]) then
			return list[i]
		end
	end
	return nil
end

return HeistBook
