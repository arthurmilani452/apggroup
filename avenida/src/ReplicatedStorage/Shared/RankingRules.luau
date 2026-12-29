--[[
	RankingRules (ModuleScript em ReplicatedStorage > Shared)
	Os painéis de líderes da praça: as contas, sem API do Roblox (dá para testar no Lune).
	  RankingRules.WeekKey(unixSeconds, utcOffsetHours)  -> "2026-52": a semana ISO (começa na segunda 00:00 do fuso; a semana 1 tem
	                                                        a primeira quinta do ano, então o ano da chave é o dessa quinta)
	  RankingRules.AddEarned(week, amount, key)          -- soma um ganho no { Key, Earned } do save; semana nova = zera primeiro
	  RankingRules.Short(n)                              -> "$950", "$12,5K", "$1,2M", "$3,4B" (corta, nunca arredonda para cima); as letras são as do Format
	  RankingRules.Pack(n) / Unpack(v)                   -> o valor como fica guardado (o placar do Roblox só aceita inteiro até 9 quintilhões, e exato só até 9
	                                                        quadrilhões): até um quatrilhão é o próprio número, como sempre foi; daí em diante, comprimido, na mesma ordem
	  RankingRules.Clean(entries, exclude, top)          -> cópia sem os de fora, do maior para o menor (empate: menor Id), até top
	  RankingRules.Entered(before?, after)               -> os Ids do after que não estavam no before (sem before: é a primeira
	                                                        leitura do servidor, ninguém "entrou")
	  RankingRules.AddHeist(week, key)                   -- mais um roubo entregue no Heists do save (a semana nova zera, como o ganho)
	  RankingRules.Heists(week, key)                     -> quantos roubos a pessoa entregou nessa semana (0 se o save é de outra)
	  RankingRules.Merge(entries, live, exclude, top)    -> o Top com os valores de agora de quem está no servidor: live = Id -> valor (vale o de
	                                                        live, mesmo que seja menor; abaixo de 1 a pessoa sai da lista)
	  RankingRules.Played(seconds)                       -> "42min", "3h 05min", "1.204h": o tempo de jogo
	  RankingRules.Left(seconds)                         -> "3d 4h", "4h 12min", "9min": quanto falta para a semana virar
	  RankingRules.Chase(entries, id, value, top)        -> (o lugar dela ou nil, quanto falta para o de cima, ou para o último do Top)
	  RankingRules.ReadEvery(players, cfg)               -> de quanto em quanto tempo ler os placares (s): com pouca gente, mais devagar (os limites do
	                                                        Roblox crescem com a gente que está jogando)
]]

local Format = require(script.Parent.Format)

local RankingRules = {}

export type Week = { Key: string, Earned: number, Heists: number? }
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
		week.Heists = 0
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

function RankingRules.AddHeist(week: Week, key: string)
	RankingRules.AddEarned(week, 0, key) -- a virada da semana é uma só, para o ganho e para os roubos
	week.Heists = RankingRules.Heists(week, key) + 1
end

function RankingRules.Heists(week: any, key: string): number
	local n = if type(week) == "table" and week.Key == key then week.Heists else nil
	return if finite(n) and n > 0 then math.floor(n) else 0
end

function RankingRules.Merge(entries: { Entry }, live: { [number]: number }, exclude: { number }, top: number): { Entry }
	local out = {}
	for _, entry in entries do
		if live[entry.Id] == nil then
			table.insert(out, { Id = entry.Id, Value = entry.Value })
		end
	end
	for id, value in live do
		if value >= 1 then
			table.insert(out, { Id = id, Value = value })
		end
	end
	return RankingRules.Clean(out, exclude, top)
end

function RankingRules.Played(seconds: number): string
	local minutes = if finite(seconds) and seconds > 0 then seconds // 60 else 0
	local hours = minutes // 60
	if hours < 1 then
		return string.format("%dmin", minutes)
	elseif hours < 1000 then
		return string.format("%dh %02dmin", hours, minutes % 60)
	end
	return string.format("%d.%03dh", hours // 1000, hours % 1000)
end

function RankingRules.Left(seconds: number): string
	local minutes = math.max(1, math.ceil((if finite(seconds) then seconds else 0) / 60))
	local hours = minutes // 60
	if hours >= 24 then
		return string.format("%dd %dh", hours // 24, hours % 24)
	elseif hours >= 1 then
		return string.format("%dh %dmin", hours, minutes % 60)
	end
	return string.format("%dmin", minutes)
end

function RankingRules.Chase(entries: { { Id: any, Value: number } }, id: any, value: number, top: number): (number?, number)
	for i, entry in entries do
		if entry.Id == id then
			return i, if i > 1 then math.max(1, entries[i - 1].Value - entry.Value) else 0
		end
	end
	local last = entries[top]
	return nil, if last then math.max(1, last.Value - value) else 1
end

function RankingRules.ReadEvery(players: number, cfg: { ReadEvery: number, ReadSlow: number, Few: number }): number
	return if players <= cfg.Few then cfg.ReadSlow else cfg.ReadEvery
end

return RankingRules
