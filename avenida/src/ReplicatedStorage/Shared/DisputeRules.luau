--[[
	DisputeRules: o placar da DISPUTA de cada servidor, sem Roblox (o Lune testa). Uma linha por casa: { Id, Name, Plot, Farm, Income, Level?, Neighbor? }
	(Farm = o nível da máquina; Income = o que ela imprime por segundo, sem passe nem bônus; Level = o nível da esteira). O servidor (Game/Crown) junta
	as linhas e escreve no atributo Rows de ReplicatedStorage.Dispute; a lista de jogadores e a janela DISPUTA leem daqui.
	  DisputeRules.Value(linha, tipo)       - o número que a tela mostra: "Farm" = dólares por segundo; "Speed" = km/h, já com o nível da base (nil = não concorre)
	  DisputeRules.Rank(linhas, tipo, id)   - { First, Of, Place?, Ahead?, Gap, Need?, Next?, Lead }: o primeiro, de quantos, em que lugar `id` está, quem
	                                          está logo na frente, quanto falta para alcançar, em que nível passa (nil = o da frente já está no último);
	                                          e, para o primeiro, quem vem atrás e a quanto
	  DisputeRules.Shoe(linhas, dono)       - quem fica com o sapato de ouro: o maior km/h da tela, entre quem já treinou (nível 1 para cima). Empate: quem já o tinha
	  DisputeRules.Told(agora, antes, treinou, id) - o sapato mudou de esteira: o que `id` lê (a chave do texto), ou nil. Só há o que dizer quando quem ficou
	                                          com ele acabou de treinar: quem chega ao servidor já mais rápido, ou um vizinho, não passou ninguém
	  DisputeRules.Rival(linhas, id)        - com quem `id` corre na esteira: quem está logo na frente dele; para o primeiro, quem vem logo atrás; nil = sozinho.
	                                          É o gancho do racha de minijogo entre dois vizinhos, que fica para depois: hoje a janela DISPUTA lê daqui
	  DisputeRules.Card(linhas, tipo, id, dono?) - o que o cartão da janela DISPUTA diz para `id`: { First?, Value, Mine?, Fill, Head?, Line?, Tip? }: quem está na
	                                          frente e o número dele; o meu número e quanto ele enche da barra (0 a 1); e três frases { Key, Args }: o meu
	                                          lugar, quanto falta e como passar. `dono` = quem está com o sapato de ouro: na esteira, o primeiro é ele
	  DisputeRules.Clean(lista)             - só as linhas inteiras do que veio do servidor
]]

local Formulas = require(script.Parent.Formulas)
local LevelBook = require(script.Parent.LevelBook)
local LevelRules = require(script.Parent.LevelRules)
local TreadmillRules = require(script.Parent.TreadmillRules)

local DisputeRules = {}

export type Row = { Id: number, Name: string, Plot: number, Farm: number, Income: number, Level: number?, Neighbor: boolean? }
export type Words = { Key: string, Args: { [string]: any } }
export type Card = { First: Row?, Value: number, Mine: number?, Fill: number, Head: Words?, Line: Words?, Tip: Words? }
export type Rank = { First: Row?, Of: number, Place: number?, Ahead: Row?, Gap: number, Need: number?, Next: Row?, Lead: number }

local function number(value: any): number?
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then value else nil
end

function DisputeRules.Value(row: Row, kind: string): number?
	if kind == "Farm" then
		return number(row.Income)
	end
	local level = number(row.Level)
	return if level then TreadmillRules.Shown(TreadmillRules.Speed(level), row.Farm) else nil -- (Farm = o nível da base)
end

-- o nível em que `me` passa de `row` (a esteira dela conta com a base que ela tem)
local function need(row: Row, kind: string, me: Row): number?
	if kind == "Speed" then
		local level, top = number(me.Level) or 0, DisputeRules.Value(row, kind) or 0
		while TreadmillRules.Need(level) do
			level += 1
			if TreadmillRules.Shown(TreadmillRules.Speed(level), me.Farm) > top then
				return level
			end
		end
		return nil
	end
	for level = 1, LevelBook.Open do -- só o que já dá para comprar
		if Formulas.FarmIncome(level) > row.Income then
			return level
		end
	end
	return nil
end

function DisputeRules.Rank(rows: { Row }, kind: string, id: number): Rank
	local list: { { Row: Row, Value: number } } = {}
	for _, row in rows do
		local value = DisputeRules.Value(row, kind)
		if value then
			table.insert(list, { Row = row, Value = value })
		end
	end
	table.sort(list, function(a, b)
		if a.Value ~= b.Value then
			return a.Value > b.Value
		end
		if (a.Row.Id == id) ~= (b.Row.Id == id) then
			return a.Row.Id == id -- empatado, a pessoa se vê na frente
		end
		return a.Row.Plot < b.Row.Plot
	end)
	local out: Rank = { First = if list[1] then list[1].Row else nil, Of = #list, Gap = 0, Lead = 0 }
	for i, one in list do
		if one.Row.Id == id then
			local place = 1
			while list[place].Value > one.Value do
				place += 1
			end
			out.Place = place
			if place > 1 then
				local ahead = list[place - 1]
				out.Ahead, out.Gap, out.Need = ahead.Row, ahead.Value - one.Value, need(ahead.Row, kind, one.Row)
			elseif list[i + 1] then
				out.Next, out.Lead = list[i + 1].Row, one.Value - list[i + 1].Value
			end
			break
		end
	end
	return out
end

function DisputeRules.Shoe(rows: { Row }, holder: number?): Row?
	local best: Row?, top = nil, 0
	for _, row in rows do
		local level = if (number(row.Level) or 0) >= 1 then DisputeRules.Value(row, "Speed") or 0 else 0
		if level >= 1 and (level > top or level == top and best and (row.Id == holder or best.Id ~= holder and row.Plot < best.Plot)) then
			best, top = row, level
		end
	end
	return best
end

function DisputeRules.Rival(rows: { Row }, id: number): Row?
	local rank = DisputeRules.Rank(rows, "Speed", id)
	return rank.Ahead or rank.Next
end

local function find(rows: { Row }, id: number?): Row?
	for _, row in rows do
		if row.Id == id then
			return row
		end
	end
	return nil
end

function DisputeRules.Card(rows: { Row }, kind: string, id: number, holder: number?): Card
	local function say(key: string, args: { [string]: any }?): Words
		return { Key = key, Args = args or {} }
	end
	local rank, me = DisputeRules.Rank(rows, kind, id), find(rows, id)
	local first = rank.First
	if kind == "Speed" then
		local shoe = DisputeRules.Shoe(rows, holder)
		if not shoe then
			return { Value = 0, Fill = 0, Head = if first then say("DISPUTE_NONE") else nil, Tip = if first then say("DISPUTE_START") else nil }
		end
		first = shoe
	end
	local out: Card = { First = first, Value = if first then DisputeRules.Value(first, kind) or 0 else 0, Fill = 0 }
	if not me or not rank.Place then
		return out
	end
	local mine = DisputeRules.Value(me, kind) or 0
	local ahead = rank.Ahead
	out.Mine = mine
	if ahead then
		out.Fill = math.clamp(mine / math.max(1, mine + rank.Gap), 0, 1)
		out.Head = say("DISPUTE_PLACE", { n = rank.Place, of = rank.Of })
		out.Line = say("DISPUTE_GAP", { n = rank.Gap, name = ahead.Name })
		if rank.Need then
			out.Tip = say("DISPUTE_NEED", { level = rank.Need, name = ahead.Name })
		elseif kind == "Speed" and LevelRules.Kmh(1, ahead.Farm) > LevelRules.Kmh(1, me.Farm) then -- só treinando não dá: a base dele corre mais
			out.Tip = say("DISPUTE_BASE", { name = ahead.Name })
		else
			out.Tip = say("DISPUTE_TOP", { name = ahead.Name })
		end
		return out
	end
	out.Fill = 1
	local mineFirst = first == me
	out.Head = if mineFirst then say("DISPUTE_FIRST") else say("DISPUTE_PLACE", { n = 1, of = rank.Of })
	local other = if mineFirst then rank.Next else first
	if not other then
		out.Line = say("DISPUTE_ALONE")
	elseif mineFirst and rank.Lead > 0 then
		out.Line = say("DISPUTE_LEAD", { n = rank.Lead, name = other.Name })
	else -- empatados: um nível a mais resolve
		local level = need(me, kind, me)
		out.Line = say("DISPUTE_TIE", { name = other.Name })
		out.Tip = if level then say("DISPUTE_NEED", { level = level, name = other.Name }) else nil
	end
	return out
end

function DisputeRules.Told(now: Row?, before: Row?, trained: boolean, id: number): string?
	if not now or not trained or before and before.Id == now.Id then
		return nil
	end
	return if id == now.Id then "SHOE_GOT" elseif before and id == before.Id then "SHOE_LOST" else nil
end

function DisputeRules.Clean(list: any): { Row }
	local out: { Row } = {}
	if type(list) ~= "table" then
		return out
	end
	for _, row in list do
		if type(row) == "table" and number(row.Id) and type(row.Name) == "string" and number(row.Plot) and number(row.Farm) and number(row.Income) then
			table.insert(out, row)
		end
	end
	return out
end

return DisputeRules
