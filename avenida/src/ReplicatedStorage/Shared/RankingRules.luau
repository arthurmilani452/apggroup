--[[
	RankingRules (ModuleScript em ReplicatedStorage > Shared)
	Ranking dos mais ricos: as contas, sem API do Roblox (dá para testar no Lune).
	  RankingRules.WeekKey(unixSeconds, utcOffsetHours)  -> "2026-52": a semana ISO (começa na segunda 00:00 do fuso; a semana 1 tem
	                                                        a primeira quinta do ano, então o ano da chave é o dessa quinta)
	  RankingRules.AddEarned(week, amount, key)          -- soma um ganho no { Key, Earned } do save; semana nova = zera primeiro
	  RankingRules.Short(n)                              -> "$950", "$12,5K", "$1,2M", "$3,4B" (corta, nunca arredonda para cima); as letras são as do Format
	  RankingRules.Pack(n) / Unpack(v)                   -> o valor como fica guardado (o placar do Roblox só aceita inteiro até 9 quintilhões, e exato só até 9
	                                                        quadrilhões): até um quatrilhão é o próprio número, como sempre foi; daí em diante, comprimido, na mesma ordem
	  RankingRules.Clean(entries, exclude, top)          -> cópia sem os de fora, do maior para o menor (empate: menor Id), até top
	  RankingRules.Entered(before?, after)               -> os Ids do after que não estavam no before (sem before: é a primeira
	                                                        leitura do servidor, ninguém "entrou")
]]

local Format = require(script.Parent.Format)

local RankingRules = {}

export type Week = { Key: string, Earned: number }
export type Entry = { Id: number, Value: number }

local DAY = 86400

-- dia 1 de janeiro do ano, em dias desde 1/1/1970
local function yearStart(year: number): number
	return 365 * (year - 1970) + (year - 1969) // 4 - (year - 1901) // 100 + (year - 1601) // 400
end

function RankingRules.WeekKey(unixSeconds: number, utcOffsetHours: number): string
	local day = (unixSeconds + utcOffsetHours * 3600) // DAY
	local thursday = day - (day + 3) % 7 + 3 -- 1/1/1970 foi uma quinta: (dia + 3) % 7 = 0 na segunda
	local year = 1970 + thursday // 365.2425
	if yearStart(year) > thursday then
		year -= 1
	elseif yearStart(year + 1) <= thursday then
		year += 1
	end
	return string.format("%04d-%02d", year, (thursday - yearStart(year)) // 7 + 1)
end

local function finite(n: any): boolean
	return type(n) == "number" and n == n and math.abs(n) ~= math.huge
end

function RankingRules.AddEarned(week: Week, amount: number, key: string)
	if week.Key ~= key then
		week.Key = key
		week.Earned = 0
	end
	if not finite(week.Earned) then
		week.Earned = 0
	end
	if finite(amount) and amount > 0 then
		week.Earned += math.floor(amount)
	end
end

function RankingRules.Short(n: number): string
	if not finite(n) or n < 1 then
		return "$0"
	end
	for i = #Format.Suffixes, 2, -1 do
		local size = 1000 ^ (i - 1)
		if n >= size then
			local tenths = math.floor(n / size * 10 + 1e-6)
			local rest = tenths % 10
			return string.format("$%d", tenths // 10) .. (if rest > 0 then "," .. rest else "") .. Format.Suffixes[i]
		end
	end
	return string.format("$%d", math.floor(n))
end

local PLAIN, STEP = 1e15, 1e13 -- o número cru até PLAIN; depois, STEP por casa decimal: ainda cabem mais de 400 casas

function RankingRules.Pack(n: number): number
	if not finite(n) or n < 1 then
		return 0
	elseif n <= PLAIN then
		return math.floor(n)
	end
	return PLAIN + math.floor((math.log10(n) - 15) * STEP + 0.5)
end

function RankingRules.Unpack(value: number): number
	return if value <= PLAIN then value else 10 ^ (15 + (value - PLAIN) / STEP)
end

function RankingRules.Clean(entries: { Entry }, exclude: { number }, top: number): { Entry }
	local out = {}
	for _, entry in entries do
		if not table.find(exclude, entry.Id) then
			table.insert(out, entry)
		end
	end
	table.sort(out, function(a, b)
		if a.Value ~= b.Value then
			return a.Value > b.Value
		end
		return a.Id < b.Id
	end)
	for i = #out, top + 1, -1 do
		out[i] = nil
	end
	return out
end

function RankingRules.Entered(before: { number }?, after: { number }): { number }
	local out = {}
	if before then
		for _, id in after do
			if not table.find(before, id) then
				table.insert(out, id)
			end
		end
	end
	return out
end

return RankingRules
