--[[
	HaulRules (ModuleScript em ReplicatedStorage > Shared): as contas da ENTREGA PREMIADA (os números: Shared/HaulBook; o servidor: Game/Haul). Puro: sem serviços do
	Roblox (o Lune testa: haul_spec).
	O campo do save: Haul = { Mark = a última marca que já passou, Twice = o dia em que o dobro já saiu, Day = o dia do fogo, Used = quantos sacos já pegaram fogo desde
	que ele acendeu, From = o tempo de jogo (s) em que acendeu }. O dia é o de Brasília, o das missões (MissionRules.Day).
	  HaulRules.Counts(malote)                    - este malote entra na conta? Só o roubo de uma loja (caixa ou item): nunca a casa de outro, o tesouro, o golpe grande
	                                                (Museu e Banco têm o prêmio deles) nem a sobra da fuga da cadeia
	  HaulRules.Clean(save)                       - o save sem nada torto (sempre uma tabela nova)
	  HaulRules.Seal(save, entregas)              - na entrada: as marcas que já ficaram para trás não pagam mais. Quem já jogava ganha a próxima, sem chuva
	  HaulRules.Streak(seguidas, última, agora)   - quantas ainda valem: sem entregar, esfria de degrau em degrau
	  HaulRules.Lit(save, dia, jogado)            - o save com o fogo aceso de novo, se já é outro dia ou se ele já descansou
	  HaulRules.Step(save, seguidas)              - o degrau do fogo do saco que ele pega agora (0 = sem fogo)
	  HaulRules.Percent(degrau)                   - quanto a mais ele paga, em % inteiros
	  HaulRules.Double(save, dia, dias, último)   - o próximo roubo de loja paga em dobro? dias e último = os do Tomorrow
	  HaulRules.Extra(normal, degrau, dobro)      - (o a mais do fogo, o do dobro): cada um sobre o que o malote já pagaria com os bônus dela. Somam, nunca se multiplicam
	  HaulRules.Next(marca)                       - a próxima: o número da entrega e a linha do prêmio
	  HaulRules.Due(marca, entregas)              - a marca que esta entrega alcançou (o número e a linha), ou nil
	  HaulRules.Prize(linha, save.Arms, armas)    - { kind, amount, id? }: o que ela dá a esta pessoa ("Parts", "Decoder", "Cookie" ou "Arm")
	  HaulRules.Give(perfil, prêmio)              - põe no save
	  HaulRules.Word(prêmio)                      - (a chave do nome dele no Strings, o {n} dela)
	  HaulRules.Icon(prêmio)                      - o desenho dele (AssetIds)
]]

local ArmRules = require(script.Parent.ArmRules)
local Book = require(script.Parent.HaulBook)
local Config = require(script.Parent.Config)
local HeistBook = require(script.Parent.HeistBook)
local LookRules = require(script.Parent.LookRules)
local ShopBook = require(script.Parent.ShopBook)

local HaulRules = {}

export type Save = { Mark: number, Twice: number, Day: number, Used: number, From: number }
export type Prize = { kind: string, amount: number, id: string? }

local H, M = Book.Hot, Book.Marks
local TOP = #H.Steps

local function whole(value: any): number
	return if type(value) == "number" and value == value and math.abs(value) < 1e15 then math.max(0, math.floor(value)) else 0
end

function HaulRules.Counts(m: any): boolean
	if type(m) ~= "table" or m.Plain == true or (m.Kind ~= "shop" and m.Kind ~= "loot") or type(m.ShopId) ~= "string" then
		return false
	end
	local heist = HeistBook.Find(m.ShopId)
	return ShopBook.Find(m.ShopId) ~= nil and not (heist ~= nil and heist.Big)
end

function HaulRules.Clean(raw: any): Save
	local box = if type(raw) == "table" then raw else {}
	return { Mark = whole(box.Mark), Twice = whole(box.Twice), Day = whole(box.Day), Used = whole(box.Used), From = whole(box.From) }
end

---------------------------------------------------------------------
-- A mão quente e o dobro
---------------------------------------------------------------------

function HaulRules.Streak(count: number, last: number, now: number): number
	return math.max(0, whole(count) - math.max(0, math.floor((now - last) / H.Cool)))
end

function HaulRules.Lit(save: Save, day: number, played: number): Save
	-- (o relógio de outro servidor pode estar um pouco adiantado: amanhã ainda vale)
	if (save.Day == day or save.Day == day + 1) and played >= save.From and played - save.From < H.Refill then
		return save
	end
	save.Day, save.Used, save.From = day, 0, whole(played)
	return save
end

function HaulRules.Step(save: Save, streak: number): number
	return if H.On and save.Used < H.Fuel then math.min(whole(streak), TOP) else 0
end

function HaulRules.Percent(step: any): number
	local more = if type(step) == "number" then H.Steps[step] else nil
	return if more then math.floor(more * 100 + 0.5) else 0
end

function HaulRules.Double(save: Save, day: number, days: any, last: any): boolean
	local played = whole(days) + (if whole(last) < day then 1 else 0) -- hoje também conta, mesmo antes de a primeira entrega contar o dia
	return Book.Twice.On and played >= Book.Twice.Day and save.Twice < day
end

function HaulRules.Extra(normal: number, step: number, double: boolean): (number, number)
	if not (normal > 0 and normal < math.huge) then
		return 0, 0
	end
	return math.floor(normal * (H.Steps[step] or 0) + 0.5), if double then math.floor(normal + 0.5) else 0
end

---------------------------------------------------------------------
-- As marcas
---------------------------------------------------------------------

function HaulRules.Next(mark: number): (number, { [string]: any })
	for _, row in M.List do
		if row.At > mark then
			return row.At, row
		end
	end
	local last = M.List[#M.List].At
	local n = math.floor((mark - last) / M.Every) + 1
	return last + n * M.Every, M.Loop[(n - 1) % #M.Loop + 1]
end

function HaulRules.Due(mark: number, delivered: number): (number?, { [string]: any }?)
	local at: number?, row: { [string]: any }? = nil, nil
	local nextAt, nextRow = HaulRules.Next(mark)
	while M.On and nextAt <= delivered do -- passou de mais de uma (uma versão sem isto no meio): só a última paga
		at, row = nextAt, nextRow
		nextAt, nextRow = HaulRules.Next(nextAt)
	end
	return at, row
end

function HaulRules.Seal(save: Save, delivered: any): Save
	save.Mark = HaulRules.Due(save.Mark, whole(delivered)) or save.Mark
	return save
end

-- a arma rara: a primeira que falta entre as das armas que ela já tem; senão, a primeira que falta
local function armFor(arms: any, weapons: any): any?
	local save = ArmRules.Clean(arms)
	local any = nil
	for _, def in if Config.RareArms.On then Config.RareArms.List else {} do
		if not save.Own[def.Id] then
			if type(weapons) == "table" and type(weapons[def.Weapon]) == "number" then
				return def
			end
			any = any or def
		end
	end
	return any
end

function HaulRules.Prize(row: { [string]: any }, arms: any, weapons: any): Prize
	local def = if row.Arm then armFor(arms, weapons) else nil
	if def then
		return { kind = "Arm", amount = 1, id = def.Id }
	end
	local one = if row.Arm then M.Full else row
	if one.Parts then
		return { kind = "Parts", amount = one.Parts }
	elseif one.Cookies then
		return { kind = "Cookie", amount = one.Cookies }
	end
	return { kind = "Decoder", amount = one.N or 1, id = one.Decoder }
end

function HaulRules.Word(prize: Prize): (string, number)
	if prize.kind == "Decoder" then
		return (if prize.amount > 1 then "MARK_DECODERS_" else "MARK_DECODER_") .. string.upper(tostring(prize.id)), prize.amount
	end
	return "MARK_" .. string.upper(prize.kind), prize.amount
end

function HaulRules.Icon(prize: Prize): string
	if prize.kind == "Decoder" then
		return "decod_" .. string.lower(tostring(prize.id))
	elseif prize.kind == "Arm" then
		return "rara_" .. (ArmRules.Number(prize.id) or 1)
	end
	return if prize.kind == "Cookie" then "biscoito_ouro" else "pecas"
end

function HaulRules.Give(profile: any, prize: Prize)
	if prize.kind == "Parts" then
		profile.Parts = whole(profile.Parts) + prize.amount
	elseif prize.kind == "Cookie" then
		local looks = LookRules.Clean(profile.Looks)
		looks.Cookies += prize.amount
		profile.Looks = looks
	elseif prize.kind == "Decoder" and prize.id then
		if type(profile.Decoders) ~= "table" then
			profile.Decoders = {}
		end
		profile.Decoders[prize.id] = whole(profile.Decoders[prize.id]) + prize.amount
	elseif prize.kind == "Arm" and prize.id then
		profile.Arms = ArmRules.Win(ArmRules.Clean(profile.Arms), prize.id)
	end
end

return HaulRules
