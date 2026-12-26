--[[
	GiftRules: as contas dos PRESENTES por tempo de jogo (Config.Gifts), sem Roblox (o Lune testa: gift_spec). São doze por dia, e cada um abre quando a
	pessoa já jogou aquele tanto hoje. Quem conta o tempo, decide e paga é o servidor (Game/Gifts); a tela só mostra.
	`played` = o tempo de jogo da vida toda, em segundos (Data.PlayTimeNow). O do dia é a diferença para o Base, o número que ele tinha quando o dia começou
	para ele: por isso cair e voltar não perde nada, e ficar fora não conta.
	  GiftRules.Day(agora)                    o dia de Brasília (o mesmo das missões)
	  GiftRules.Clean(save)                   { Day, Base, Got, Count } sem nada torto (sempre uma tabela nova). Got = um bit por presente já pego;
	                                          Count = quantos ele já ganhou na vida
	  GiftRules.Visit(save, agora, played)    (o save de hoje, os que ficaram prontos num dia anterior e ninguém pegou: { k }, já marcados e contados)
	  GiftRules.Played(save, played)          quantos segundos ele jogou hoje
	  GiftRules.Ready(save, k, played)        dá para pegar o k agora?
	  GiftRules.Open(save, played)            { k }: todos os que estão esperando
	  GiftRules.Next(save, played)            (k, quantos segundos faltam) do próximo que ainda não abriu; nil = já abriram todos
	  GiftRules.Take(save, k, played)         marca como pego -> valeu? (quem paga vem depois: nunca o contrário)
	  GiftRules.Give(tools, profile, { k }, renda)   põe os prêmios no save e devolve o que entrou, uma linha por coisa (NatalRules.Items, mais "Cookie")
	  GiftRules.What(k, renda)                { { kind, amount, id? } }: o que vem no k, para a etiqueta dele na tela
]]

local Config = require(script.Parent.Config)
local LookRules = require(script.Parent.LookRules)
local MissionRules = require(script.Parent.MissionRules)
local NatalRules = require(script.Parent.NatalRules)

local GiftRules = {}

export type Save = { Day: number, Base: number, Got: number, Count: number }
export type Item = { kind: string, amount: number, id: string? }

local LIST = Config.Gifts.List
local ALL = bit32.lshift(1, #LIST) - 1

local function whole(value: any): number
	return if type(value) == "number" and value == value and math.abs(value) < 1e15 then math.max(0, math.floor(value)) else 0
end

local function bitOf(k: number): number
	return bit32.lshift(1, k - 1)
end

function GiftRules.Day(now: number): number
	return MissionRules.Day(Config.Missions, now)
end

function GiftRules.Clean(raw: any): Save
	local box = if type(raw) == "table" then raw else {}
	-- (um bit de um presente que esta versão não tem sai, e os daqui ficam: zerar tudo daria os doze outra vez)
	return { Day = whole(box.Day), Base = whole(box.Base), Got = bit32.band(whole(box.Got), ALL), Count = whole(box.Count) }
end

function GiftRules.Played(save: Save, played: number): number
	return math.max(0, played - save.Base)
end

function GiftRules.Taken(save: Save, k: number): boolean
	return bit32.band(save.Got, bitOf(k)) ~= 0
end

function GiftRules.Ready(save: Save, k: any, played: number): boolean
	local gift = if type(k) == "number" then LIST[k] else nil
	return gift ~= nil and not GiftRules.Taken(save, k) and GiftRules.Played(save, played) >= gift.At
end

function GiftRules.Open(save: Save, played: number): { number }
	local open = {}
	for k in LIST do
		if GiftRules.Ready(save, k, played) then
			table.insert(open, k)
		end
	end
	return open
end

function GiftRules.Next(save: Save, played: number): (number?, number?)
	local today = GiftRules.Played(save, played)
	for k, gift in LIST do
		if today < gift.At then
			return k, gift.At - today
		end
	end
	return nil, nil
end

function GiftRules.Take(save: Save, k: any, played: number): boolean
	if not GiftRules.Ready(save, k, played) then
		return false
	end
	save.Got = bit32.bor(save.Got, bitOf(k))
	save.Count += 1
	return true
end

function GiftRules.Visit(raw: any, now: number, played: number): (Save, { number })
	local save, day = GiftRules.Clean(raw), GiftRules.Day(now)
	-- (o relógio de outro servidor pode estar um pouco adiantado: amanhã ainda vale)
	if save.Day == day or save.Day == day + 1 then
		return save, {}
	end
	local owed = {}
	if save.Day > 0 and save.Day < day then
		for _, k in GiftRules.Open(save, played) do
			GiftRules.Take(save, k, played)
			table.insert(owed, k)
		end
	end
	return { Day = day, Base = math.max(0, math.floor(played)), Got = 0, Count = save.Count }, owed
end

---------------------------------------------------------------------
-- O que vem dentro
---------------------------------------------------------------------

function GiftRules.What(k: number, income: number): { Item }
	local gift = LIST[k]
	local list: { Item } = NatalRules.Items({
		Money = MissionRules.Money(gift.Seconds or 0, income), Smoke = gift.Smoke or 0, Banana = gift.Banana or 0, Parts = gift.Parts or 0, Decoder = gift.Decoder,
	} :: any) :: any
	if gift.Cookies then
		table.insert(list, 1, { kind = "Cookie", amount = gift.Cookies })
	end
	return list
end

function GiftRules.Give(tools: any, profile: any, which: { number }, income: number): { Item }
	local sum: { Item } = {}
	local at: { [string]: Item } = {}
	local function add(item: Item)
		local name = item.kind .. (item.id or "")
		local row = at[name]
		if row then
			row.amount += item.amount
		else
			row = { kind = item.kind, amount = item.amount, id = item.id }
			at[name] = row
			table.insert(sum, row)
		end
	end
	for _, k in which do
		local gift = LIST[k]
		-- a ferramenta que não cabe na mochila vira dinheiro, como nas missões
		local got = MissionRules.Give(Config.Missions, tools, profile, gift, income)
		if gift.Cookies then
			local looks = LookRules.Clean(profile.Looks)
			looks.Cookies += gift.Cookies
			profile.Looks = looks
			add({ kind = "Cookie", amount = gift.Cookies })
		end
		for _, item in NatalRules.Items(got :: any) do
			add(item :: any)
		end
	end
	return sum
end

return GiftRules
