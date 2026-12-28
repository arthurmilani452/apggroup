--[[
	DisputeRules: o placar da DISPUTA de cada servidor, sem Roblox (o Lune testa). Uma linha por casa: { Id, Name, Plot, Farm, Income, Level?, Neighbor? }
	(Farm = o nível da máquina; Income = o que ela imprime por segundo, sem passe nem bônus; Level = o nível da esteira). O servidor (Game/Crown) junta
	as linhas e escreve no atributo Rows de ReplicatedStorage.Dispute; a lista de jogadores e a janela DISPUTA leem daqui.
	  DisputeRules.Value(linha, tipo)       - o número que a tela mostra: "Farm" = dólares por segundo; "Speed" = km/h (nil = não concorre)
	  DisputeRules.Rank(linhas, tipo, id)   - { First, Of, Place?, Ahead?, Gap, Need?, Next?, Lead }: o primeiro, de quantos, em que lugar `id` está, quem
	                                          está logo na frente, quanto falta para alcançar, em que nível passa (nil = o da frente já está no último);
	                                          e, para o primeiro, quem vem atrás e a quanto
	  DisputeRules.Shoe(linhas, dono)       - quem fica com o sapato de ouro: o maior nível de esteira (de 1 para cima). Empate: quem já o tinha
	  DisputeRules.Told(agora, antes, treinou, id) - o sapato mudou de esteira: o que `id` lê (a chave do texto), ou nil. Só há o que dizer quando quem ficou
	                                          com ele acabou de treinar: quem chega ao servidor já mais rápido, ou um vizinho, não passou ninguém
	  DisputeRules.Rival(linhas, id)        - com quem `id` corre na esteira: quem está logo na frente dele; para o primeiro, quem vem logo atrás; nil = sozinho.
	                                          É o gancho do racha de minijogo entre dois vizinhos, que fica para depois: hoje a janela DISPUTA lê daqui
	  DisputeRules.Clean(lista)             - só as linhas inteiras do que veio do servidor
]]

local Config = require(script.Parent.Config)
local Formulas = require(script.Parent.Formulas)
local TreadmillRules = require(script.Parent.TreadmillRules)

local DisputeRules = {}

export type Row = { Id: number, Name: string, Plot: number, Farm: number, Income: number, Level: number?, Neighbor: boolean? }
export type Rank = { First: Row?, Of: number, Place: number?, Ahead: Row?, Gap: number, Need: number?, Next: Row?, Lead: number }

local function number(value: any): number?
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then value else nil
end

function DisputeRules.Value(row: Row, kind: string): number?
	if kind == "Farm" then
		return number(row.Income)
	end
	local level = number(row.Level)
	return if level then TreadmillRules.Shown(TreadmillRules.Speed(level)) else nil
end

-- o nível em que `kind` passa de `row`
local function need(row: Row, kind: string): number?
	if kind == "Speed" then
		local level = (row.Level :: number) + 1
		return if TreadmillRules.Need(level - 1) then level else nil
	end
	for level = 1, Config.Farm.MaxLevel do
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
				out.Ahead, out.Gap, out.Need = ahead.Row, ahead.Value - one.Value, need(ahead.Row, kind)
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
		local level = number(row.Level) or 0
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
