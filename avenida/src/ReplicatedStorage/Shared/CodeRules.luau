--[[
	CodeRules (ModuleScript em ReplicatedStorage > Shared)
	A SENHA DO DIA do BARÃO TOUCINHO (Config.DailyCode): as contas, sem serviços do Roblox (o Lune testa: code_spec). Quem usa: Game/DailyCode (sorteia,
	confere e paga) e a tela (CodeGame, CodeScreen e CodePig). now = segundos Unix (os.time()).
	Uma senha ou um palpite é um texto com o número de cada desenho (a ordem do Config.DailyCode.Signs): "1352" = Coxinha, Pombo, Chave, Pastel.
	A resposta de uma janela é um número: 2 = verde (no lugar certo), 1 = amarelo (tem, em outro lugar), 0 = cinza (não tem).
	  CodeRules.Day(now) / Left(now)         -> o dia de Brasília, e quantos segundos faltam para ele virar (o mesmo das missões)
	  CodeRules.Key(day)                     -> "2026-12-25": a chave do dia no DataStore
	  CodeRules.Clock(seconds)               -> horas e minutos, para cima: nunca promete antes da hora
	  CodeRules.Draw(rand)                   -> uma senha nova; rand() dá um número de 0 a 1. O servidor usa o Random do Roblox, sem semente: o código
	                                            é público, então a senha nunca pode sair de uma conta que alguém refaça em casa
	  CodeRules.Is(text)                     -> é uma senha? (quatro desenhos que existem, sem repetir)
	  CodeRules.Clean(list)                  -> o palpite que veio da tela ({ 1, 3, 5, 2 }) como texto, ou nil se não serve
	  CodeRules.Mark(code, guess)            -> a resposta das quatro janelas
	  CodeRules.Right(marks) / Near(marks)   -> abriu? / foi por pouco? (três no lugar, ou os quatro desenhos certos fora de ordem)
	  CodeRules.Start(save, day)             -> arruma o save e, se o dia é novo, zera os palpites. Os cofres abertos nunca zeram
	  CodeRules.Try(save, day, code, guess)  -> anota a tentativa no save de uma vez, sem esperar nada no meio, e devolve o que ela valeu:
	                                            { Marks, N, Won, Over, Near, Minutes, Extra, Mark?, Pig? } (Extra = os minutos dos marcos; Pig = o
	                                            porquinho que ela acabou de ganhar). Não valeu: nil e o motivo ("DAY", "OVER", "SAME")
	  CodeRules.Next(total) / Pig(total)     -> o próximo marco { At, Left, Minutes, Pig? }, ou nil / o melhor porquinho que ela já tem, ou nil
	  CodeRules.Money(minutes, income, zone) -> dólares inteiros: minutos da máquina dela, com piso pela zona da arma
	  CodeRules.State(save, day, code, now, world) -> tudo que a tela pode saber. A senha só entra depois do fim. Não mexe no save
	  CodeRules.InBed(x, z)                  -> o ponto da praça cai dentro de um canteiro? (as moedas do espirro não caem nas flores)
]]

local Config = require(script.Parent.Config)
local MissionRules = require(script.Parent.MissionRules)

local CodeRules = {}

local C = Config.DailyCode
local DAY = 86400

export type Save = { Day: number, Tries: { string }, Won: boolean, Total: number, Marks: number }
export type Result = { Marks: { number }, N: number, Won: boolean, Over: boolean, Near: boolean, Minutes: number, Extra: number, Mark: number?, Pig: string? }
export type Goal = { At: number, Left: number, Minutes: number, Pig: string? }
export type Row = { Guess: string, Marks: { number } }
export type State = {
	Day: number, Left: number, Tries: { Row }, Won: boolean, Over: boolean, Total: number, Next: Goal?, Pig: string?,
	Code: string?, -- só depois do fim
	Wait: boolean?, -- a senha deste servidor ainda não chegou
	World: number?, -- quantos abriram hoje no mundo; nil = não se sabe, e a linha some
}

local function whole(n: any, least: number, most: number): number
	return if type(n) == "number" and n == n and math.abs(n) ~= math.huge then math.clamp(math.floor(n), least, most) else least
end

---------------------------------------------------------------------
-- O dia
---------------------------------------------------------------------

function CodeRules.Day(now: number): number
	return MissionRules.Day(Config.Missions, now)
end

function CodeRules.Left(now: number): number
	return MissionRules.NextAt(Config.Missions, now) - now
end

function CodeRules.Key(day: number): string
	return os.date("!%Y-%m-%d", day * DAY) :: any
end

function CodeRules.Clock(seconds: number): (number, number)
	local minutes = math.max(1, math.ceil(seconds / 60))
	return minutes // 60, minutes % 60
end

---------------------------------------------------------------------
-- A senha e a resposta
---------------------------------------------------------------------

function CodeRules.Draw(rand: () -> number): string
	local bag, out = {}, ""
	for i = 1, #C.Signs do
		bag[i] = i
	end
	for _ = 1, C.Slots do
		out ..= table.remove(bag, math.min(#bag, 1 + math.floor(rand() * #bag))) :: number
	end
	return out
end

function CodeRules.Is(text: any): boolean
	if type(text) ~= "string" or #text ~= C.Slots then
		return false
	end
	local seen = {}
	for i = 1, #text do
		local n = string.byte(text, i) - 48
		if n < 1 or n > #C.Signs or seen[n] then
			return false
		end
		seen[n] = true
	end
	return true
end

function CodeRules.Clean(list: any): string?
	if type(list) ~= "table" then
		return nil
	end
	local count = 0
	for _ in list do
		count += 1
	end
	local text = ""
	for i = 1, C.Slots do
		local n = list[i]
		if type(n) ~= "number" or n % 1 ~= 0 or n < 1 or n > #C.Signs then
			return nil
		end
		text ..= string.format("%d", n)
	end
	return if count == C.Slots and CodeRules.Is(text) then text else nil
end

function CodeRules.Mark(code: string, guess: string): { number }
	local marks = {}
	for i = 1, C.Slots do
		local at = string.find(code, string.sub(guess, i, i), 1, true)
		marks[i] = if at == i then 2 elseif at then 1 else 0
	end
	return marks
end

local function count(marks: { number }, least: number): number
	local n = 0
	for _, mark in marks do
		if mark >= least then
			n += 1
		end
	end
	return n
end

function CodeRules.Right(marks: { number }): boolean
	return count(marks, 2) == C.Slots
end

function CodeRules.Near(marks: { number }): boolean
	return not CodeRules.Right(marks) and (count(marks, 2) == C.Slots - 1 or count(marks, 1) == C.Slots)
end

---------------------------------------------------------------------
-- O save
---------------------------------------------------------------------

function CodeRules.Start(save: any, day: number)
	save.Day, save.Total, save.Marks = whole(save.Day, 0, 1e9), whole(save.Total, 0, 1e9), whole(save.Marks, 0, #C.Marks)
	save.Won = save.Won == true
	local tries, seen = {}, {}
	for _, guess in if type(save.Tries) == "table" then save.Tries else {} do
		if #tries < C.Tries and CodeRules.Is(guess) and not seen[guess] then
			seen[guess] = true
			table.insert(tries, guess)
		end
	end
	save.Tries = tries
	if save.Day < day then -- relógio que volta não dá outra vez
		save.Day, save.Tries, save.Won = day, {}, false
	end
end

function CodeRules.Try(save: Save, day: number, code: string, guess: string): (Result?, string?)
	if save.Day ~= day then
		return nil, "DAY"
	elseif save.Won or #save.Tries >= C.Tries then
		return nil, "OVER"
	elseif table.find(save.Tries, guess) then
		return nil, "SAME"
	end
	table.insert(save.Tries, guess)
	local marks, n = CodeRules.Mark(code, guess), #save.Tries
	local won = CodeRules.Right(marks)
	local over = won or n >= C.Tries
	local result: Result = { Marks = marks, N = n, Won = won, Over = over, Near = CodeRules.Near(marks), Minutes = 0, Extra = 0, Mark = nil, Pig = nil }
	if won then
		save.Won = true
		save.Total += 1
		result.Minutes = C.Minutes[n]
		while save.Marks < #C.Marks and save.Total >= C.Marks[save.Marks + 1].At do
			save.Marks += 1
			local mark = C.Marks[save.Marks]
			result.Extra += mark.Minutes
			result.Mark, result.Pig = mark.At, mark.Pig or result.Pig
		end
	elseif over then
		result.Minutes = C.Lose
	end
	return result, nil
end

---------------------------------------------------------------------
-- Os marcos e o dinheiro
---------------------------------------------------------------------

function CodeRules.Next(total: number): Goal?
	for _, mark in C.Marks do
		if total < mark.At then
			return { At = mark.At, Left = mark.At - total, Minutes = mark.Minutes, Pig = mark.Pig }
		end
	end
	return nil
end

function CodeRules.Pig(total: number): string?
	local best = nil
	for _, mark in C.Marks do
		if total >= mark.At then
			best = mark.Pig or best
		end
	end
	return best
end

-- o caixa da loja grande da zona; zona sem loja aberta (o Centro Financeiro) vale a de antes dela
local CASH: { number } = {}
for _, shop in Config.Shops do
	if shop.Enabled then
		CASH[shop.Zone] = shop.Money
	end
end

function CodeRules.Money(minutes: number, income: number, zone: number): number
	local cash = CASH[1]
	for n = 2, whole(zone, 1, 99) do
		cash = CASH[n] or cash
	end
	local machine = if type(income) == "number" and income == income and income > 0 and income < math.huge then income else 0
	return math.floor(math.max(minutes * 60 * machine, minutes * C.Floor * cash) + 0.5)
end

---------------------------------------------------------------------
-- Para a tela
---------------------------------------------------------------------

function CodeRules.State(save: any, day: number, code: string?, now: number, world: number?): State
	local mine: any = { Day = save.Day, Tries = save.Tries, Won = save.Won, Total = save.Total, Marks = save.Marks }
	CodeRules.Start(mine, day)
	local over = mine.Won or #mine.Tries >= C.Tries or mine.Day > day
	-- quem abriu leva o próprio cartão para qualquer servidor: a senha é o último palpite dela (um servidor sem DataStore tem outra)
	local answer = if mine.Won and #mine.Tries > 0 then mine.Tries[#mine.Tries] else code
	local rows: { Row } = {}
	for i, guess in mine.Tries do
		rows[i] = { Guess = guess, Marks = if answer then CodeRules.Mark(answer, guess) else table.create(C.Slots, 0) }
	end
	return {
		Day = day, Left = CodeRules.Left(now), Tries = rows, Won = mine.Won, Over = over, Total = mine.Total, Next = CodeRules.Next(mine.Total),
		Pig = CodeRules.Pig(mine.Total), Code = if over then answer else nil, Wait = if answer then nil else true, World = world,
	}
end

-- o ponto (x, z) da praça cai dentro de um canteiro? Eles ficam em roda, um a cada Every graus, com o lado comprido na volta do círculo
function CodeRules.InBed(x: number, z: number): boolean
	local B = C.Rain.Beds
	local angle, r = math.deg(math.atan2(z, x)) - B.First, math.sqrt(x * x + z * z)
	local off = math.rad(angle - B.Every * math.round(angle / B.Every)) -- quanto falta para o meio do canteiro mais perto
	return math.abs(r * math.cos(off) - B.Radius) < B.Deep / 2 + B.Edge and math.abs(r * math.sin(off)) < B.Wide / 2 + B.Edge
end

return CodeRules
