--[[
	TreasureRules (ModuleScript em ReplicatedStorage > Shared): as contas dos TESOUROS, sem Roblox (o Lune testa). Os números: Shared/TreasureBook.
	O save (Data.Treasures) é { List = { { Item, Finish } }, Given }: List vai do que rende mais para o que rende menos, e o lugar no mostruário é a posição
	nela (o 1 é o do meio, atrás). Given = o mostruário já foi estreado (o primeiro item, ou os da estante de quem já jogava).
	  TreasureRules.Clean(save)                    -> o save em ordem: só item que existe, acabamento de 1 a 3, do melhor para o pior
	  TreasureRules.Slots(casa)                    -> quantos lugares
	  TreasureRules.Rate(item, acabamento?)        -> $ por segundo (0 = não é item de vitrine)
	  TreasureRules.Shown(save, casa)              -> os que estão no mostruário agora: { { Item, Finish, Rate, Out } }
	  TreasureRules.Income(save, casa)             -> a soma dos que estão no lugar (o que alguém está levando não rende)
	  TreasureRules.Put(save, casa, item, acabamento) -> põe; devolve { Item, Finish, Rate, Place, Out?, Gain } ou nil (não melhora nada). Out = o item que saiu
	                                                  para dar o lugar; Gain = quanto a renda subiu
	  TreasureRules.Remove(save, item, acabamento) -> tira um; true se tirou
	  TreasureRules.Fill(save, casa, troféus)      -> a estreia de quem já jogava: os melhores da estante dele. Devolve quantos entraram
	  TreasureRules.Next(save, casa, zona)         -> o próximo a buscar: { Item, ShopId, Rarity, Zone, Rate } ou nil. zona = a mais longe que ele alcança
	  TreasureRules.CanSteal(vítima, agora)        -> (true) ou (false, chave do aviso). vítima = { Save, House, Shield, Grown, Last }
	  TreasureRules.Rank(bases)                    -> a disputa da praça. bases = { { Key, Id, Name, Text } }; devolve { { Key, Id, Name, Value, Place, Medal } }, do que
	                                                  rende mais ao que rende menos (o que alguém está levando ainda conta). Medal = 1 a 3, ou nil: o último nunca leva
	  TreasureRules.Moved(antes, agora, id)        -> a virada de `id` entre duas disputas: { Up, Who, Place, Gap } ou nil. Só vale quando o valor de alguém mudou: quem
	                                                  entra e quem sai do jogo não passa ninguém
	  TreasureRules.Encode(save, casa) / Decode(texto) -> "Coxinha=1,Prancha=2*": o atributo Treasures do terreno, na ordem dos lugares; * = alguém está levando
	Quem está sendo levado fica no save da vítima com Out = true até a entrega: se o servidor cair, ou alguém sair, o tesouro nunca some nem dobra.
]]

local Book = require(script.Parent.TreasureBook)
local TrophyRules = require(script.Parent.TrophyRules)

local TreasureRules = {}

export type One = { Item: string, Finish: number, Out: boolean? }
export type Save = { List: { One }, Given: boolean }
export type News = { Item: string, Finish: number, Rate: number, Place: number, Gain: number, Out: string? }
export type Goal = { Item: string, ShopId: string, Rarity: string, Zone: number, Rate: number }
export type Shown = { Item: string, Finish: number, Rate: number, Out: boolean }

local MOST = Book.Slots[#Book.Slots]
local ORDER = { Comum = 1, Raro = 2, Epico = 3, Lendario = 4 }

function TreasureRules.Slots(house: any): number
	return Book.Slots[math.clamp(math.floor(tonumber(house) or 1), 1, #Book.Slots)]
end

function TreasureRules.Rate(item: any, finish: any?): number
	local trophy = TrophyRules.Of(item)
	local row = trophy and Book.Rates[trophy.Zone]
	local base = row and (row :: any)[(trophy :: any).Rarity]
	if not base then
		return 0
	end
	return math.floor(base * (Book.Shine[tonumber(finish) or 1] or 1) + 0.5)
end

local function sort(list: { One })
	table.sort(list, function(a, b)
		local x, y = TreasureRules.Rate(a.Item, a.Finish), TreasureRules.Rate(b.Item, b.Finish)
		if x ~= y then
			return x > y
		elseif a.Finish ~= b.Finish then
			return a.Finish > b.Finish
		end
		return a.Item < b.Item
	end)
end

function TreasureRules.Clean(save: any): Save
	local out: Save = { List = {}, Given = type(save) == "table" and save.Given == true }
	local list = if type(save) == "table" and type(save.List) == "table" then save.List else {}
	for _, one in list do
		if type(one) == "table" and TreasureRules.Rate(one.Item) > 0 then
			local finish = tonumber(one.Finish)
			table.insert(out.List, { Item = one.Item, Finish = if finish == 2 or finish == 3 then finish else 1, Out = if one.Out == true then true else nil })
		end
	end
	sort(out.List)
	while #out.List > MOST do
		table.remove(out.List)
	end
	return out
end

function TreasureRules.Shown(save: any, house: any): { Shown }
	local out: { Shown } = {}
	local slots = TreasureRules.Slots(house)
	for i, one in TreasureRules.Clean(save).List do
		if i <= slots then
			table.insert(out, { Item = one.Item, Finish = one.Finish, Rate = TreasureRules.Rate(one.Item, one.Finish), Out = one.Out == true })
		end
	end
	return out
end

function TreasureRules.Income(save: any, house: any): number
	local sum = 0
	if Book.On then
		for _, one in TreasureRules.Shown(save, house) do
			sum += if one.Out then 0 else one.Rate
		end
	end
	return sum
end

function TreasureRules.Put(save: Save, house: any, item: any, finish: any): News?
	local rate = TreasureRules.Rate(item, finish)
	if rate <= 0 then
		return nil
	end
	local slots, before = TreasureRules.Slots(house), TreasureRules.Income(save, house)
	local out: string? = nil
	if #save.List >= slots then
		-- o que alguém está levando não pode sair daqui: ele ainda volta, ou vira de quem levou
		local worst: number? = nil
		for i, one in save.List do
			if not one.Out and (worst == nil or TreasureRules.Rate(one.Item, one.Finish) <= TreasureRules.Rate(save.List[worst].Item, save.List[worst].Finish)) then
				worst = i
			end
		end
		if not worst or TreasureRules.Rate(save.List[worst].Item, save.List[worst].Finish) >= rate then
			return nil
		end
		out = table.remove(save.List, worst).Item
	end
	local new: One = { Item = item, Finish = if finish == 2 or finish == 3 then finish else 1 }
	table.insert(save.List, new)
	sort(save.List)
	return { Item = item, Finish = new.Finish, Rate = rate, Place = table.find(save.List, new) :: number, Out = out, Gain = TreasureRules.Income(save, house) - before }
end

function TreasureRules.Remove(save: Save, item: any, finish: any): boolean
	-- primeiro o que está marcado como levado: com dois iguais, é ele que sai
	for _, marked in { true, false } do
		for i, one in save.List do
			if one.Item == item and one.Finish == finish and (one.Out == true) == marked then
				table.remove(save.List, i)
				return true
			end
		end
	end
	return false
end

function TreasureRules.Fill(save: Save, house: any, trophies: any): number
	local all: { One } = {}
	for item, finish in if type(trophies) == "table" then trophies else {} do
		if TreasureRules.Rate(item) > 0 then
			table.insert(all, { Item = item, Finish = finish })
		end
	end
	sort(all) -- a tabela do save não tem ordem: os melhores primeiro, e o empate pelo nome
	local n = 0
	for _, one in all do
		n += if TreasureRules.Put(save, house, one.Item, one.Finish) then 1 else 0
	end
	return n
end

function TreasureRules.Next(save: any, house: any, zone: any): Goal?
	local clean = TreasureRules.Clean(save)
	local slots, reach = TreasureRules.Slots(house), math.clamp(math.floor(tonumber(zone) or 1), 1, #Book.Rates)
	local least = 0 -- quanto o novo tem de passar: nada com lugar vago; cheio, o pior de todos
	if #clean.List >= slots then
		local last = clean.List[slots]
		least = TreasureRules.Rate(last.Item, last.Finish)
	end
	local held: { [string]: boolean } = {}
	for _, one in clean.List do
		held[one.Item] = true
	end
	local best: TrophyRules.Trophy? = nil
	-- o mais fácil que melhora: primeiro na zona mais longe que ele alcança, e daí para perto; o Lendário (que nem sempre está lá) por último
	for z = reach, 1, -1 do
		for _, trophy in TrophyRules.Zone(z) do
			if not held[trophy.Item] and TreasureRules.Rate(trophy.Item) > least then
				if not best or ORDER[trophy.Rarity] < ORDER[best.Rarity] or ORDER[trophy.Rarity] == ORDER[best.Rarity] and z == best.Zone and trophy.Place < best.Place then
					best = trophy
				end
			end
		end
		if best and best.Rarity ~= "Lendario" then
			break
		end
	end
	return if best then { Item = best.Item, ShopId = best.ShopId, Rarity = best.Rarity, Zone = best.Zone, Rate = TreasureRules.Rate(best.Item) } else nil
end

function TreasureRules.CanSteal(victim: any, now: number): (boolean, string?)
	local shown = TreasureRules.Shown(victim.Save, victim.House)
	local here = 0
	for _, one in shown do
		here += if one.Out then 0 else 1
	end
	if not Book.On or here == 0 then
		return false, nil
	elseif victim.Grown ~= true or (tonumber(victim.Shield) or 0) > 0 then
		return false, "TREASURE_SHIELD"
	elseif here ~= #shown then
		return false, "TREASURE_BUSY" -- alguém já está levando um
	elseif here < Book.Steal.Least then
		return false, "TREASURE_LAST"
	elseif victim.Last and now - victim.Last < Book.Steal.Every then
		return false, "TREASURE_REST"
	end
	return true, nil
end

function TreasureRules.Encode(save: any, house: any): string
	local out = {}
	for _, one in TreasureRules.Shown(save, house) do
		table.insert(out, `{one.Item}={one.Finish}{if one.Out then "*" else ""}`)
	end
	return table.concat(out, ",")
end

function TreasureRules.Decode(text: any): { Shown }
	local out: { Shown } = {}
	for item, finish, star in string.gmatch(if type(text) == "string" then text else "", "(%w+)=(%d)(%*?)") do
		local n = tonumber(finish) or 1
		table.insert(out, { Item = item, Finish = n, Rate = TreasureRules.Rate(item, n), Out = star == "*" })
	end
	return out
end

export type Base = { Key: any, Id: number, Name: string, Text: any, Times: number? } -- Times = quantas vezes o rendimento cresceu com a base dele (LevelRules.Scale)
export type Row = { Key: any, Id: number, Name: string, Value: number, Place: number, Medal: number? }

function TreasureRules.Rank(bases: { Base }): { Row }
	local rows: { Row } = {}
	for _, base in bases do
		local value = 0
		for _, one in TreasureRules.Decode(base.Text) do
			value += one.Rate
		end
		value *= base.Times or 1
		if value > 0 then
			table.insert(rows, { Key = base.Key, Id = base.Id, Name = base.Name, Value = value, Place = 0 } :: any)
		end
	end
	table.sort(rows, function(a, b)
		return if a.Value ~= b.Value then a.Value > b.Value else a.Id < b.Id
	end)
	for place, row in rows do
		row.Place = if place > 1 and rows[place - 1].Value == row.Value then rows[place - 1].Place else place -- empatados dividem o lugar
		row.Medal = if row.Place <= 3 and row.Value > rows[#rows].Value then row.Place else nil
	end
	return rows
end

function TreasureRules.Moved(before: { Row }, now: { Row }, id: number): { Up: boolean, Who: string, Place: number, Gap: number }?
	local function find(rows: { Row }, who: number): Row?
		for _, row in rows do
			if row.Id == who then
				return row
			end
		end
		return nil
	end
	local was, is = find(before, id), find(now, id)
	if not was or not is then
		return nil
	end
	local passed: Row?, passedBy: Row? = nil, nil
	for _, row in now do
		local old = find(before, row.Id)
		if old and row.Id ~= id then
			if old.Value >= was.Value and row.Value < is.Value and is.Value > was.Value then
				passed = passed or row -- o de mais valor entre os que ficaram para trás
			elseif old.Value <= was.Value and row.Value > is.Value then
				passedBy = row -- o de menos valor entre os que passaram: é o próximo a alcançar
			end
		end
	end
	if passed then
		return { Up = true, Who = passed.Name, Place = is.Place, Gap = is.Value - passed.Value }
	elseif passedBy then
		return { Up = false, Who = passedBy.Name, Place = is.Place, Gap = passedBy.Value - is.Value }
	end
	return nil
end

return TreasureRules
