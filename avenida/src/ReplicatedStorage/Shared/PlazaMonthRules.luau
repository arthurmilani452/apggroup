--[[
	PlazaMonthRules (ModuleScript em ReplicatedStorage > Shared)
	A Praça do mês: as contas, sem serviços do Roblox (o Lune testa: praca_mes_spec). cfg = Config.PlazaMonth; natal = Config.Natal;
	now = segundos Unix (os.time()). As datas do Config são { ano, mês, dia } de Brasília; o tema vale do começo do primeiro dia ao fim
	do último.
	  O calendário
	  PlazaMonthRules.Stamp(cfg, date)          -> os segundos Unix da 0h desse dia no fuso do cfg.UtcOffset, ou nil (data que não existe)
	  PlazaMonthRules.Theme(cfg, natal, now)    -> o tema que vale agora, ou nil (a praça de sempre, com o chafariz). Um só: o primeiro da
	                                               lista. No Natal, nenhum (nem com o cfg.Test). Tema sem o modelo do palco (Stage) é
	                                               rascunho e não vale. cfg.Test = o Id de um tema: vale fora da data
	  PlazaMonthRules.Find(cfg, id)             -> o tema com esse Id, ou nil
	  PlazaMonthRules.Ahead(cfg, now)           -> algum tema vale agora ou ainda vai valer? (senão o servidor nem liga a praça do mês)
	  PlazaMonthRules.Check(cfg, natal)         -> { erro... }: data que não existe, tema em cima de outro ou do Natal, curto demais para o
	                                               prêmio, nome repetido. O teste não deixa publicar um calendário com erro
	  PlazaMonthRules.Asleep(cfg, natal, pieces, now) -> { [modelo] = true }: os modelos dos temas que NÃO valem agora, que o servidor nem
	                                               carrega (nada deles no mapa nem na memória do celular). A peça de vestir de um prêmio
	                                               (pieces = Costume.Pieces) acorda no primeiro dia do tema dele e fica: é de quem ganhou
	  PlazaMonthRules.Day(cfg, now)             -> o número do dia no fuso (vira à meia-noite de Brasília)
	  PlazaMonthRules.NextAt(cfg, natal, now)   -> a próxima meia-noite, ou nil se amanhã o tema já é outro (ou nenhum)
	  O presente
	  PlazaMonthRules.CanClaim(cfg, natal, state, now) -> (pode, motivo?): PLAZA_OVER sem tema; PLAZA_TODAY se o dia de agora não é MAIOR
	                                               que o salvo (relógio que volta não paga; trocar de tema no mesmo dia também não)
	  PlazaMonthRules.Gift(cfg, theme, count, income, own) -> { Theme, Number, Of, Money, Smoke, Banana, Parts, Prize? } de quem já pegou `count`
	                                               deste tema. O dinheiro é cfg.FarmSeconds da renda da máquina dele. Do cfg.Days-ésimo dia
	                                               diferente em diante vem o prêmio (Prize), para quem ainda não tem
	  PlazaMonthRules.Apply(cfg, natal, config, data, now, income) -> o presente dado, ou nil: marca o dia e soma TUDO no save de uma vez,
	                                               sem esperar nada no meio (dois pedidos juntos: só o primeiro paga). A ferramenta que não
	                                               cabe na mochila vira dinheiro pelo preço dela
	  PlazaMonthRules.Items(gift)               -> a lista da tela, como a do Natal (o prêmio vai à parte)
	  PlazaMonthRules.State(cfg, natal, state, now) -> { Theme, Count, Of, Ready, NextAt?, Mine, Reach } do State, ou nil sem tema.
	                                               Mine = o prêmio deste tema já é dele; Reach = ainda dá tempo de ganhar (a tela só promete
	                                               "dia 1 de 3" se for verdade)
	  A banda (só a tela usa)
	  PlazaMonthRules.Motion(move, beats)       -> quanto a peça (uma linha do Movers) sai do lugar, em graus (Turn) ou studs (Slide), depois de
	                                               `beats` batidas. Move: "Sway" balança para os dois lados; "Up" sai de onde está encostada e
	                                               encosta de novo no tempo; "Down" sai do alto e bate no tempo; "Kick" pula no tempo e volta
	state = data.Plaza = { Theme = o tema da conta, Day = o dia do último presente, Count = dias diferentes neste tema, Own = { [prêmio] =
	true } (para sempre) }; ausente ou estragado conta como nunca.
]]

local LevelRules = require(script.Parent.LevelRules)
local NatalRules = require(script.Parent.NatalRules)
local PurchaseRules = require(script.Parent.PurchaseRules)

local PlazaMonthRules = {}

export type Gift = { Theme: string, Number: number, Of: number, Money: number, Smoke: number, Banana: number, Parts: number, Prize: string? }

local DAY = 86400
local TOOLS = { "Smoke", "Banana" }
local LONG = { 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 }

local function whole(value: any): number
	return if type(value) == "number" and value == value and math.abs(value) ~= math.huge then value else 0
end

---------------------------------------------------------------------
-- O calendário
---------------------------------------------------------------------

local function leap(year: number): boolean
	return year % 4 == 0 and (year % 100 ~= 0 or year % 400 == 0)
end

-- os dias desde 1/1/1970 (o calendário de verdade, com os anos de 366 dias; o ano começa em março para o dia a mais cair no fim)
local function epochDay(year: number, month: number, day: number): number
	local y = if month <= 2 then year - 1 else year
	local sinceMarch = (month + 9) % 12
	return y * 365 + y // 4 - y // 100 + y // 400 + (sinceMarch * 306 + 5) // 10 + day - 1 - 719468
end

function PlazaMonthRules.Stamp(cfg: any, date: any): number?
	if type(date) ~= "table" then
		return nil
	end
	local year, month, day = date[1], date[2], date[3]
	for i = 1, 3 do
		if type(date[i]) ~= "number" or date[i] % 1 ~= 0 then
			return nil
		end
	end
	if month < 1 or month > 12 or day < 1 or day > LONG[month] + (if month == 2 and leap(year) then 1 else 0) then
		return nil
	end
	return epochDay(year, month, day) * DAY - cfg.UtcOffset * 3600
end

-- o primeiro segundo do tema e o primeiro depois dele
local function span(cfg: any, theme: any): (number?, number?)
	local from, last = PlazaMonthRules.Stamp(cfg, theme.From), PlazaMonthRules.Stamp(cfg, theme.To)
	return from, if last then last + DAY else nil
end

function PlazaMonthRules.Find(cfg: any, id: any): any?
	for _, theme in if type(cfg) == "table" and type(cfg.Themes) == "table" then cfg.Themes else {} do
		if theme.Id == id then
			return theme
		end
	end
	return nil
end

function PlazaMonthRules.Theme(cfg: any, natal: any, now: number): any?
	if type(cfg) ~= "table" or NatalRules.Active(natal, now) then
		return nil
	end
	if cfg.Test ~= nil then
		return PlazaMonthRules.Find(cfg, cfg.Test)
	end
	for _, theme in cfg.Themes do
		local from, over = span(cfg, theme)
		if type(theme.Stage) == "string" and from and over and now >= from and now < over then
			return theme
		end
	end
	return nil
end

function PlazaMonthRules.Ahead(cfg: any, now: number): boolean
	if cfg.Test ~= nil then
		return true
	end
	for _, theme in cfg.Themes do
		local _, over = span(cfg, theme)
		if type(theme.Stage) == "string" and over and now < over then
			return true
		end
	end
	return false
end

function PlazaMonthRules.Asleep(cfg: any, natal: any, pieces: any, now: number): { [string]: boolean }
	local asleep: { [string]: boolean } = {}
	local function mark(theme: any, value: boolean?)
		asleep[theme.Stage] = value :: any
		for _, row in theme.Scene or {} do
			asleep[row[1]] = value :: any
		end
	end
	local function wear(theme: any, value: boolean?)
		for _, piece in pieces[theme.Prize] or {} do
			asleep[piece] = value :: any
		end
	end
	-- primeiro dormem todos; depois acordam os prêmios dos temas que já começaram e o cenário do que vale
	for _, theme in cfg.Themes do
		if type(theme.Stage) == "string" then
			mark(theme, true)
			wear(theme, true)
		end
	end
	for _, theme in cfg.Themes do
		local from = PlazaMonthRules.Stamp(cfg, theme.From)
		if cfg.Test == theme.Id or (from and now >= from) then
			wear(theme, nil)
		end
	end
	local on = PlazaMonthRules.Theme(cfg, natal, now)
	if on then
		mark(on, nil)
	end
	return asleep
end

function PlazaMonthRules.Check(cfg: any, natal: any): { string }
	local wrong: { string } = {}
	local before: any, seen: { [string]: boolean } = nil, {}
	for _, theme in cfg.Themes do
		local function say(what: string)
			table.insert(wrong, theme.Id .. ": " .. what)
		end
		local from, over = span(cfg, theme)
		if seen[theme.Id] then
			say("nome repetido")
		end
		seen[theme.Id] = true
		if not from or not over then
			say("data que não existe")
			continue
		elseif over <= from then
			say("acaba antes de começar")
			continue
		end
		if (over - from) / DAY < cfg.Days then
			say(("dura menos que os %d dias do prêmio"):format(cfg.Days))
		end
		if type(natal) == "table" and from < natal.Until and over > natal.From then
			say("cai em cima do Natal")
		end
		if before and from < before.Over then
			say("começa antes de o " .. before.Id .. " acabar")
		end
		before = { Id = theme.Id, Over = over }
	end
	return wrong
end

function PlazaMonthRules.Day(cfg: any, now: number): number
	return NatalRules.Day(cfg, now)
end

function PlazaMonthRules.NextAt(cfg: any, natal: any, now: number): number?
	local at = (PlazaMonthRules.Day(cfg, now) + 1) * DAY - cfg.UtcOffset * 3600
	local theme = PlazaMonthRules.Theme(cfg, natal, now)
	return if theme and PlazaMonthRules.Theme(cfg, natal, at) == theme then at else nil
end

---------------------------------------------------------------------
-- O save
---------------------------------------------------------------------

local function field(state: any, key: string): number
	return whole(if type(state) == "table" then state[key] else nil)
end

-- quantos dias diferentes já pegou NESTE tema
local function daysOf(state: any, theme: any): number
	return if type(state) == "table" and state.Theme == theme.Id then math.max(0, field(state, "Count")) else 0
end

local function ownOf(state: any): { [string]: boolean }
	return if type(state) == "table" and type(state.Own) == "table" then state.Own else {}
end

function PlazaMonthRules.CanClaim(cfg: any, natal: any, state: any, now: number): (boolean, string?)
	if not PlazaMonthRules.Theme(cfg, natal, now) then
		return false, "PLAZA_OVER"
	end
	if PlazaMonthRules.Day(cfg, now) <= field(state, "Day") then
		return false, "PLAZA_TODAY"
	end
	return true, nil
end

function PlazaMonthRules.State(cfg: any, natal: any, state: any, now: number): any?
	local theme = PlazaMonthRules.Theme(cfg, natal, now)
	if not theme then
		return nil
	end
	local count, ready = daysOf(state, theme), (PlazaMonthRules.CanClaim(cfg, natal, state, now))
	local mine = ownOf(state)[theme.Prize] == true
	-- os dias em que ainda dá para pegar, com hoje se ele não pegou
	local _, over = span(cfg, theme)
	local left = if cfg.Test ~= nil or not over then cfg.Days else PlazaMonthRules.Day(cfg, over - 1) - PlazaMonthRules.Day(cfg, now) + (if ready then 1 else 0)
	return {
		Theme = theme.Id,
		Count = count,
		Of = cfg.Days,
		Ready = ready,
		NextAt = PlazaMonthRules.NextAt(cfg, natal, now),
		Mine = mine,
		Reach = mine or count + left >= cfg.Days,
	}
end

---------------------------------------------------------------------
-- O presente
---------------------------------------------------------------------

function PlazaMonthRules.Gift(cfg: any, theme: any, count: number, income: number, own: any): Gift
	local row = theme.Gifts[count % #theme.Gifts + 1]
	return {
		Theme = theme.Id,
		Number = count + 1,
		Of = cfg.Days,
		Money = math.floor((row.Money or 0) * cfg.FarmSeconds * whole(income) + 0.5),
		Smoke = row.Smoke or 0,
		Banana = row.Banana or 0,
		Parts = 0,
		Prize = if count + 1 >= cfg.Days and theme.Prize and own[theme.Prize] ~= true then theme.Prize else nil,
	}
end

function PlazaMonthRules.Apply(cfg: any, natal: any, config: any, data: any, now: number, income: number): Gift?
	local theme = PlazaMonthRules.Theme(cfg, natal, now)
	if not theme or not PlazaMonthRules.CanClaim(cfg, natal, data.Plaza, now) then
		return nil
	end
	local own = ownOf(data.Plaza)
	local gift: any = PlazaMonthRules.Gift(cfg, theme, daysOf(data.Plaza, theme), income, own)
	-- primeiro as contas; o save só muda depois, de uma vez
	local tools = {}
	for _, id in TOOLS do
		local have = PurchaseRules.EscapeCount(data, id)
		local fits = math.clamp(gift[id], 0, math.max(0, config.Escape[id].Max - have))
		gift.Money += (gift[id] - fits) * LevelRules.Price(config.Escape[id].Price, LevelRules.Level(data))
		gift[id] = fits
		tools[id] = have + fits
	end
	if gift.Prize then
		own[gift.Prize] = true
	end
	data.Plaza = { Theme = theme.Id, Day = PlazaMonthRules.Day(cfg, now), Count = gift.Number, Own = own }
	data.Wallet = math.max(0, whole(data.Wallet) + gift.Money)
	if type(data.Escape) ~= "table" then
		data.Escape = { Smoke = 0, Banana = 0, Skate = false }
	end
	for id, count in tools do
		data.Escape[id] = count
	end
	return gift
end

function PlazaMonthRules.Items(gift: Gift): { NatalRules.Item }
	return NatalRules.Items(gift :: any)
end

---------------------------------------------------------------------
-- A banda
---------------------------------------------------------------------

function PlazaMonthRules.Motion(move: any, beats: number): number
	local p = (beats / move.Beats + (move.Phase or 0)) % 1
	local wave = if move.Move == "Kick" then (1 - p) ^ 2
		elseif move.Move == "Up" then math.sin(math.pi * p)
		elseif move.Move == "Down" then 1 - math.sin(math.pi * p)
		else math.sin(2 * math.pi * p)
	return (move.Turn or move.Slide) * wave
end

return PlazaMonthRules
