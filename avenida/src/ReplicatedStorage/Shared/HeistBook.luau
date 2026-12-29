--[[
	HeistBook (ModuleScript em ReplicatedStorage > Shared)
	A lista de golpes que o celular mostra, montada do Config (lojas abertas, golpes grandes e lojinhas). Só conta e ordena, sem serviços do Roblox
	(testada no Lune). Quem decide se um roubo vale é sempre o servidor.
	  HeistBook.List()            - as lojas e os golpes grandes, do que paga menos ao que paga mais: { Id, Big, Small, Folder, Money, Danger,
	                                Weapon, Icon, At }; Folder = a pasta do prédio no Workspace
	  HeistBook.All()             - os mesmos e as lojinhas (Config.SmallShops), na mesma ordem: a lista do celular
	  HeistBook.Find(id)          - um deles (lojinha também), ou nil
	  HeistBook.State(golpe, x)   - "open" | "closed" (sem estoque na rodada) | "wait" (reabre só para mim) | "busy" (tem gente), quantos
	                                segundos faltam (ou nil) e quanto resta na loja (ou nil). x = { Now, Stock, Closed, RoundEndsAt,
	                                Cooldown, HeldBy, UserId, ReopenAt = o golpe do servidor inteiro (o Banco Cofrão) }: o que a tela já
	                                sabe; faltando notícia, conta como aberto
	  HeistBook.Ready(golpe, armas, kmh?) - tem a arma sugerida, ou uma melhor, e corre o que o lugar pede (SpeedGate)? Sem o kmh, só a arma
	  HeistBook.Pick(armas, aberto, kmh?) - a sugestão: o que paga mais entre os abertos que a pessoa encara (nunca uma lojinha)
]]
local AssetIds = require(script.Parent.AssetIds) :: { [string]: string }
local Config = require(script.Parent.Config)
local ShopBook = require(script.Parent.ShopBook)
local SpeedGate = require(script.Parent.SpeedGate)

-- Out = para onde olha a porta de um prédio de canto, virado na rua (nil: de frente para ela, como as lojas); Half e Depth, a meia largura e o fundo dele
export type Place = { X: number, Z: number, Out: { X: number, Z: number }?, Half: number?, Depth: number? }
export type Heist = { Id: string, Big: boolean, Small: boolean, Folder: string, Money: number, Danger: number, Weapon: string, Icon: string, At: Place }

local HeistBook = {}

local ICONS = {
	Pastelaria = "pastelaria", Quiosque = "quiosque", Posto = "posto", Eletronicos = "eletronicos", Joalheria = "joalheria", MuseuSol = "museu",
	Padaria = "padaria", Sorveteria = "sorveteria", Brinquedos = "brinquedos", Arcade = "arcade", Relojoaria = "relojoaria", Cofrao = "cofre",
}
-- as seis lojas de 27/12: o desenho é o loja_<nome>; até ele ter ID, o de loja
local function iconOf(id: string): string
	local own = "loja_" .. string.lower(id)
	return ICONS[id] or (if (AssetIds[own] or "") ~= "" then own elseif Config.SmallShops[id] then "loja" else "malote")
end
local R = Config.Route

-- onde fica o caixa dele. O golpe de canto (Turn: o Banco Cofrão) marca a porta da frente, no fim da zona dele e virada para quem chega: a mesma
-- conta do builder/cofrao.py
local function placeOf(def: any, small: boolean): Place
	if def.Turn then
		local a = math.rad(def.Turn)
		return {
			X = Config.Map.AvenueStartX + def.Zone * Config.Map.ZoneLength - def.Back, Z = def.Side * (R.ShopZ + def.Deep),
			Out = { X = -math.sin(a), Z = -def.Side * math.cos(a) }, Half = def.Half, Depth = def.Depth,
		}
	end
	return { X = def.Start + R.ShopX, Z = def.Side * (if small then Config.SmallShop.RegisterZ else R.ShopZ) }
end

local list: { Heist } = {} -- as lojas e os golpes grandes
local all: { Heist } = {} -- e as lojinhas
local byId: { [string]: Heist } = {}
for _, folder in ShopBook.FOLDERS do
	local big, small = folder == "BigHeists", folder == "SmallShops"
	for id, def: any in (Config :: any)[folder] do
		-- o golpe grande de uma zona que ainda não abriu não está no mapa: fica fora da lista
		if (big and def.Zone <= Config.Map.ActiveZones) or def.Enabled then
			local heist: Heist = {
				Id = id,
				Big = big,
				Small = small,
				Folder = folder,
				Money = def.Money,
				Danger = math.clamp(def.Zone, 1, Config.Stars.Max),
				Weapon = def.Weapon,
				Icon = iconOf(id),
				At = placeOf(def, small),
			}
			table.insert(all, heist)
			if not small then
				table.insert(list, heist)
			end
			byId[id] = heist
		end
	end
end
-- as duas lojinhas de uma zona pagam igual: primeiro a que fica mais perto da praça (a ordem nunca muda de uma vez para outra)
local function cheaper(a: Heist, b: Heist): boolean
	return if a.Money ~= b.Money then a.Money < b.Money else a.At.X < b.At.X
end
table.sort(list, cheaper)
table.sort(all, cheaper)

function HeistBook.List(): { Heist }
	return list
end

function HeistBook.All(): { Heist }
	return all
end

function HeistBook.Find(id: any): Heist?
	return byId[id]
end

function HeistBook.State(heist: Heist, x: { [string]: any }): (string, number?, number?)
	local mine = (tonumber(x.Cooldown) or 0) - x.Now
	if heist.Big then
		mine = math.max(mine, (tonumber(x.ReopenAt) or 0) - x.Now)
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

function HeistBook.Ready(heist: Heist, weapons: any, kmh: number?): boolean
	return best(weapons) >= Config.Weapons[heist.Weapon].Index and (kmh == nil or SpeedGate.May(heist.Id, kmh))
end

function HeistBook.Pick(weapons: any, open: (Heist) -> boolean, kmh: number?): Heist?
	for i = #list, 1, -1 do
		if HeistBook.Ready(list[i], weapons, kmh) and open(list[i]) then
			return list[i]
		end
	end
	return nil
end

return HeistBook
