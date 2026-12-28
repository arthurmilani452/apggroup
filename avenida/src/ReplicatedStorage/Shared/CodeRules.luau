--[[
	CodeRules (ModuleScript em ReplicatedStorage > Shared)
	A SENHA DO DIA do BARÃO TOUCINHO (Config.DailyCode): as contas, sem serviços do Roblox (o Lune testa: code_spec). Quem usa: Game/DailyCode (sorteia,
	confere e paga) e a tela (CodeGame, CodeScreen e CodePig). now = segundos Unix (os.time()).
	Uma senha ou um palpite é um texto com o número de cada desenho (a ordem do Config.DailyCode.Signs): "1352" = Coxinha, Pombo, Chave, Pastel.
	A resposta de uma janela é um número: 2 = verde (no lugar certo), 1 = amarelo (tem, em outro lugar), 0 = cinza (não tem).
	  CodeRules.Day(now) / Left(now)         -> o dia de Brasília, e quantos segundos faltam para ele virar (o mesmo das missões)
	  CodeRules.Key(day)                     -> "2026-12-25": a chave do dia no DataStore
	  CodeRules.Clock(seconds)               -> horas e minutos, para cima: nunca promete antes da hora
	  CodeRules.OfDay(day)                   -> a senha daquele dia, calculada só pela data. É a conta que o robô do Discord refaz: só soma, vezes, resto e
	                                            divisão inteira, sempre abaixo de 2^53
	  CodeRules.Fixed(day)                   -> naquele dia vale a conta da data? (desde o Config.DailyCode.From)
	  CodeRules.Draw(rand)                   -> uma senha sorteada, para os outros dias; rand() dá um número de 0 a 1, e o servidor usa o Random do Roblox,
	                                            sem semente
	  CodeRules.Is(text)                     -> é uma senha? (quatro desenhos que existem, sem repetir)
	  CodeRules.Clean(list)                  -> o palpite que veio da tela ({ 1, 3, 5, 2 }) como texto, ou nil se não serve
	  CodeRules.Mark(code, guess)            -> a resposta das quatro janelas
	  CodeRules.Right(marks) / Near(marks)   -> abriu? / foi por pouco? (três no lugar, ou os quatro desenhos certos fora de ordem)
	  CodeRules.Start(save, day)             -> arruma o save e, se o dia é novo, zera os palpites. Os cofres abertos nunca zeram
	  CodeRules.Try(save, day, code, guess)  -> anota a tentativa no save de uma vez, sem esperar nada no meio, e devolve o que ela valeu:
	                                            { Marks, N, Won, Over, Near, Minutes, Extra, Mark?, Pig? } (Extra = os minutos dos marcos; Pig = o
	                                            porquinho que ela acabou de ganhar). Não valeu: nil e o motivo ("Day", "Over", "Same")
	  CodeRules.Next(total) / Pig(total)     -> o próximo marco { At, Left, Minutes, Pig? }, ou nil / o melhor porquinho que ela já tem, ou nil
	  CodeRules.Shelf(best)                  -> os porquinhos em cima do cofre da casa, na ordem dos marcos: { Pig, Got }; Got = false é a sombra do que falta
	  CodeRules.Money(minutes, income, zone) -> dólares inteiros: minutos da máquina dela, com piso pela zona da arma
	  CodeRules.State(save, day, code, now, world) -> tudo que a tela pode saber. A senha só entra depois do fim. Não mexe no save
	  CodeRules.Known(tries)                 -> o que já se sabe de cada desenho: a melhor cor que ele teve (as teclas mostram)
	  CodeRules.Refusal(who)                 -> por que a tela não abre agora (a chave do aviso), ou nil. who = { Ready = o State já chegou, Tutorial, Carrying,
	                                            Chased, RaceIn }, os atributos da pessoa como estão
	  CodeRules.Shot(aspect, room, free?)    -> a câmera na barriga do porco: altura, distância, e quanto ela vira de lado e para baixo (radianos), no quadro dele
	  CodeRules.Pose(act, t, calm)           -> o porco no segundo t de Blink, Twitch, Laugh, Gulp ou Sneeze: quanto cada peça gira (graus, no eixo dela) e
	                                            anda (x, y, z; a frente é -Z), quanto as bochechas encheram e onde está a gota de suor (de 0 a 1)
	  CodeRules.Length(act)                  -> quanto dura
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

function CodeRules.OfDay(day: number): string
	local times, plus, prime = C.Formula[1], C.Formula[2], C.Formula[3]
	local n = (day * times + plus) % prime
	n = (n * n + plus) % prime
	n = (n * n + plus) % prime
	local bag, out = {}, ""
	for i = 1, #C.Signs do
		bag[i] = i
	end
	for _ = 1, C.Slots do -- um desenho por vez, dos que ainda sobraram: o resto da divisão diz qual, e o resultado inteiro segue para o próximo
		local size = #bag
		out ..= table.remove(bag, n % size + 1) :: number
		n //= size
	end
	return out
end

function CodeRules.Fixed(day: number): boolean
	return C.From ~= nil and day >= C.From
end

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
		return nil, "Day"
	elseif save.Won or #save.Tries >= C.Tries then
		return nil, "Over"
	elseif table.find(save.Tries, guess) then
		return nil, "Same"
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

-- best = o melhor porquinho dela (CodeRules.Pig). Sem nenhum, nada; depois do primeiro, os que faltam viram sombra: é a coleção começando
function CodeRules.Shelf(best: string?): { { Pig: string, Got: boolean } }
	local list, got = {}, false
	for i = #C.Marks, 1, -1 do
		local pig = C.Marks[i].Pig
		if pig then
			got = got or pig == best
			table.insert(list, 1, { Pig = pig, Got = got })
		end
	end
	return if got then list else {}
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

function CodeRules.Known(tries: { Row }): { [number]: number }
	local best = {}
	for _, row in tries do
		for i, mark in row.Marks do
			local sign = tonumber(string.sub(row.Guess, i, i)) or 0
			best[sign] = math.max(best[sign] or 0, mark)
		end
	end
	return best
end

-- RaceIn: na largada o servidor leva o corpo dela para o fim da avenida, e com esta tela aberta a contagem e o cronômetro ficariam escondidos
function CodeRules.Refusal(who: { Ready: boolean, Tutorial: any, Carrying: any, Chased: any, RaceIn: any }): string?
	return if not who.Ready then "CODE_WAIT"
		elseif (tonumber(who.Tutorial) or 0) <= Config.Tutorial.Steps then "CODE_NO_TUTORIAL"
		elseif (tonumber(who.Carrying) or 0) > 0 then "CODE_NO_CARRYING"
		elseif who.Chased == true then "CODE_NO_CHASED"
		elseif who.RaceIn ~= nil then "CODE_NO_RACE"
		else nil
end

-- A faixa do porco que tem de aparecer (View.Low a View.High) cabe entre o alto da tela e onde começam as teclas (room = partes da altura da tela). free = a
-- parte da largura que sobra para ele, da esquerda, com o cartão aberto do lado: a câmera vira até ele ficar no meio desse pedaço, e recua até caber
function CodeRules.Shot(aspect: number, room: { Roof: number, Floor: number }, free: number?): (number, number, number, number)
	local V = C.View
	local lens = math.tan(math.rad(V.Lens / 2))
	local tall, middle = V.High - V.Low, (V.High + V.Low) / 2
	local turn, far = 0, V.Side / (lens * aspect)
	if free then
		local a, b = math.atan(lens * aspect), math.atan(lens * aspect * (1 - 2 * free))
		turn, far = (a + b) / 2, V.Side / math.tan((a - b) / 2)
	end
	far = math.max(far, tall / (2 * (room.Floor - room.Roof)) / lens / math.cos(turn))
	local eye = middle - far * math.cos(turn) * lens * (1 - (room.Roof + room.Floor))
	if eye >= V.Least then
		return eye, far, turn, 0
	end
	-- ficaria rente ao chão (em pé, com o cartão): fica na altura do meio dele e olha para baixo
	local top, low = math.atan(lens * (1 - 2 * room.Roof)), math.atan(lens * (1 - 2 * room.Floor))
	return middle, math.max(far, tall / 2 / math.tan((top - low) / 2)), turn, (top + low) / 2
end

---------------------------------------------------------------------
-- O porco se mexendo
---------------------------------------------------------------------

export type Pose = { [string]: { number } } -- o rótulo -> { giro, x, y, z }; "Tudo" = o corpo inteiro, do pedestal para cima

local ACTS = { Blink = 0.2, Twitch = 0.5, Laugh = C.Scene.Laugh, Gulp = C.Scene.Gulp, Sneeze = C.Scene.Sneeze }
local OPEN, SHUT = 26, -78 -- a pálpebra: olho arregalado e fechado (graus)

function CodeRules.Length(act: string): number
	return ACTS[act] or 0
end

local function rise(a: number, b: number, t: number): number -- de 0 a 1, macio, entre os instantes a e b
	local u = math.clamp((t - a) / (b - a), 0, 1)
	return u * u * (3 - 2 * u)
end

local function hill(a: number, b: number, t: number): number -- sobe e desce entre a e b
	return math.sin(math.pi * math.clamp((t - a) / (b - a), 0, 1))
end

local function eyes(pose: Pose, turn: number)
	pose.OlhoE, pose.OlhoD = { turn, 0, 0, 0 }, { turn, 0, 0, 0 }
end

local function ears(pose: Pose, out: number, shake: number) -- out = para fora, as duas; shake = cada uma para um lado
	pose.OrelhaE, pose.OrelhaD = { out + shake, 0, 0, 0 }, { -out + shake, 0, 0, 0 }
end

local MOVES: { [string]: (t: number, calm: number) -> (Pose, number, number) } = {}

function MOVES.Blink(t)
	local pose = {}
	eyes(pose, SHUT * hill(0, ACTS.Blink, t))
	return pose, 0, 0
end

-- uma orelha abana, como quem espanta mosca
function MOVES.Twitch(t)
	return { OrelhaD = { -13 * hill(0, ACTS.Twitch, t) * math.abs(math.sin(t * 19)), 0, 0, 0 } }, 0, 0
end

-- ri: a barriga e as orelhas balançam, a cartola pula, os olhos apertam
function MOVES.Laugh(t, calm)
	local long = ACTS.Laugh
	local much = rise(0, 0.1, t) * (1 - rise(long - 0.2, long, t))
	local w = math.sin(t * 2 * math.pi * 5.5)
	local up, move = math.abs(w) * much * calm, w * much * calm
	local pose = {
		Barriga = { 6 * move, 0, 0.09 * up, 0 }, Focinho = { 9 * much, 0, 0.04 * up, 0 }, Cartola = { 5 * move, 0, 0.17 * up, 0 }, Rabo = { 24 * move, 0, 0, 0 },
		Monoculo = { 5 * move, 0, 0, 0 }, Tudo = { 0, 0, 0.07 * up, 0 },
	}
	eyes(pose, -44 * much)
	ears(pose, 5 * much, 15 * move)
	return pose, 0, 0
end

-- foi quase: arregala, sua e engole seco
function MOVES.Gulp(t, calm)
	local long = ACTS.Gulp
	local much, gulp = rise(0, 0.12, t) * (1 - rise(long - 0.18, long, t)), hill(0.34, 0.68, t) * calm
	local pose = {
		Barriga = { 0, 0, -0.12 * gulp, 0.05 * gulp }, Focinho = { -7 * much, 0, -0.05 * gulp, 0 }, Cartola = { -4 * much, 0, -0.05 * much, 0 }, Tudo = { 0, 0, -0.05 * gulp, 0 },
	}
	eyes(pose, OPEN * much)
	ears(pose, 14 * much, 0)
	return pose, 0, if t <= 0 or t >= long then 0 else math.clamp(t / (long - 0.1), 0.02, 1)
end

-- abriu: arregala os olhos, treme, enche a bochecha, segura... ATCHIM! A cartola voa e volta
function MOVES.Sneeze(t, calm)
	local long, boom = ACTS.Sneeze, C.Scene.Atchim
	local after = t - boom
	local quiet = 1 - rise(long - 0.25, long, t)
	local wide = rise(0, 0.14, t) * (1 - rise(0.85, 1.2, t))
	local shiver = if after < 0 then rise(0.3, 1.2, t) * calm else 0
	local cheeks = rise(0.4, 1.25, t) * (1 - rise(boom, boom + 0.08, t))
	local back = rise(0.95, boom - 0.08, t) * (1 - rise(boom, boom + 0.05, t))
	local blow = if after < 0 then 0 else math.exp(-4.4 * after) * math.cos(after * 2 * math.pi * 1.7) * rise(0, 0.04, after) * quiet * calm
	local hop = hill(0, 0.32, t) * calm
	local fly = math.clamp(after / C.Scene.Hat, 0, 1)
	local land = if fly >= 1 then math.exp(-9 * (after - C.Scene.Hat)) * math.abs(math.sin((after - C.Scene.Hat) * 2 * math.pi * 3.2)) * quiet * calm else 0
	local buzz = shiver * math.sin(t * 2 * math.pi * 16)
	local pose = {
		Tudo = { 0, 0.045 * buzz, 0.14 * hop, 0.13 * back - 0.34 * blow }, Focinho = { 24 * back - 20 * blow, 0, 0, -0.24 * blow },
		Barriga = { 2.4 * buzz, 0, 0, -0.1 * back - 0.12 * blow }, Rabo = { 30 * buzz + 40 * blow, 0, 0, 0 }, Monoculo = { 6 * buzz, 0, 0, 0 },
		Cartola = { 3 * buzz + 720 * fly * math.max(calm, 0), 0.5 * math.sin(math.pi * fly), 0.3 * hop + (0.7 + 1.9 * calm) * 4 * fly * (1 - fly) + 0.2 * land, 0 },
	}
	eyes(pose, OPEN * wide + (SHUT * rise(1.15, boom - 0.05, t) * (1 - rise(boom + 0.45, boom + 0.7, t))))
	ears(pose, -8 * wide + 30 * blow, 9 * buzz)
	return pose, cheeks, 0
end

-- calm: menos movimento (sem tremer nem pular; a cara dele continua contando a história)
function CodeRules.Pose(act: string, t: number, calm: boolean?): (Pose, number, number)
	local move = MOVES[act]
	if not move then
		return {}, 0, 0
	end
	return move(math.clamp(t, 0, ACTS[act]), if calm then 0 else 1)
end

return CodeRules
