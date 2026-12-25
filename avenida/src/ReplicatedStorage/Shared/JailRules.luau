--[[
	JailRules (ModuleScript em ReplicatedStorage > Shared): as contas da fuga da cadeia (Config.Jail). Puro: sem serviços do Roblox, testado no Lune.
	O servidor (Game/Jail) sorteia uma semente e guarda os toques; a tela (JailScene) recebe a mesma semente. O ritmo inteiro sai dela, e o estado de
	cada instante sai sempre da MESMA conta, refeita desde o começo com a lista de toques: por isso a tela mostra na hora o que o servidor vai decidir,
	e nunca precisa dizer "ganhei".
	Um toque = { At = segundos desde que o relógio andou, Down = apertou (true) ou soltou (false; só a chave usa) }.
	  • JailRules.Pick(last, roll)              o desafio da vez ("Dig", "Saw", "Key"): nunca o mesmo duas vezes seguidas; roll de 0 a 1
	  • JailRules.New(kind, seed, easy, seconds) a rodada: o ritmo todo
	  • JailRules.Accept(round, taps, at, down, now) -> boolean     o toque é possível? (ordem, 12 por segundo, nem do futuro nem velho demais)
	  • JailRules.Play(round, taps, t) -> State o estado naquele instante, com tudo o que já aconteceu (State.Marks)
	  • JailRules.Spoon(escapes) -> (qual, colher, quantas fugas faltam para a próxima ou nil, a próxima)
	  • JailRules.Time(escapes)                 quantos segundos a pessoa tem
	  • JailRules.Split(amount, clean) -> (o que sai com a pessoa, o resto)       a soma é sempre o malote inteiro
	  • JailRules.May(ask) -> boolean           esta prisão vira cadeia?
	  • JailRules.Near(points, x, z)            o índice do ponto mais perto (o bueiro da saída)
]]

local Config = require(script.Parent.Config)
local Rng = require(script.Parent.Rng)

local JailRules = {}

local J = Config.Jail

export type Tap = { At: number, Down: boolean }
export type Mark = { At: number, Name: string, N: number }
export type Round = {
	Kind: string, Seed: number, Easy: boolean, Seconds: number, Set: any, -- Set = os números do desafio, já com os da primeira vez
	Close: { number }?, -- Dig: em quanto tempo fecha cada anel
	Grain: { number }?, Snores: { { number } }?, -- Saw: o barulho de cada dente; os roncos altos { de, até }
	Wakes: { { Ear: number, Open: number, Shut: number } }?, -- Key: a orelha levanta, o olho abre, o olho fecha
}
export type State = {
	Won: number?, -- a hora em que escapou
	Part: number, -- quanto já foi (0 a 1)
	Count: number, -- acertos (Dig) ou cortes (Saw)
	Errors: number,
	Marks: { Mark }, -- o que aconteceu, em ordem: Hit, Miss, Pass (Dig); Cut, Bar, Red (Saw); Hold, Free, Caught (Key); Won
	Stuck: number, -- até quando está travado (a colher torta, o Sargento resmungando); 0 = nada
	Ring: { From: number, To: number, N: number }?, -- Dig: o anel que está fechando
	Noise: number, Snore: boolean, -- Saw
	Reach: number, Eye: string, Holding: boolean, Caught: boolean, -- Key: Eye = "Shut", "Ear" ou "Open"
}

local function between(rng: any, range: { number }): number
	return range[1] + (range[2] - range[1]) * rng:NextFloat()
end

---------------------------------------------------------------------
-- A rodada
---------------------------------------------------------------------

function JailRules.Pick(last: string?, roll: number): string
	local list = {}
	for _, kind in J.Kinds do
		if kind ~= last then
			table.insert(list, kind)
		end
	end
	return list[math.clamp(math.floor(roll * #list) + 1, 1, #list)]
end

function JailRules.New(kind: string, seed: number, easy: boolean?, seconds: number?): Round
	local set = table.clone((J :: any)[kind])
	if easy then
		for name, value in (J.Easy :: any)[kind] do
			set[name] = value
		end
	end
	local round: Round = { Kind = kind, Seed = seed, Easy = easy == true, Seconds = seconds or J.Seconds, Set = set }
	local rng = Rng.new(seed, table.find(J.Kinds, kind))
	if kind == "Dig" then
		local close = {}
		for i = 1, math.ceil(round.Seconds / (set.Close[1] + math.min(set.Rest, set.Bend))) + 2 do
			close[i] = between(rng, set.Close)
		end
		round.Close = close
	elseif kind == "Saw" then
		local grain, snores = {}, {}
		for i = 1, 64 do
			grain[i] = between(rng, set.Grain)
		end
		local at = between(rng, set.Snore) * 0.5
		while at < round.Seconds do
			table.insert(snores, { at, at + set.Loud })
			at += set.Loud + between(rng, set.Snore)
		end
		round.Grain, round.Snores = grain, snores
	else
		local wakes = {}
		local at = between(rng, set.First)
		while at < round.Seconds do
			local open = at + set.Warn
			local shut = open + between(rng, set.Open)
			table.insert(wakes, { Ear = at, Open = open, Shut = shut })
			at = shut + between(rng, set.Sleep)
		end
		round.Wakes = wakes
	end
	return round
end

function JailRules.Accept(round: Round, taps: { Tap }, at: any, down: any, now: number): boolean
	if type(at) ~= "number" or at ~= at or type(down) ~= "boolean" then
		return false
	end
	if at < 0 or at > round.Seconds or at > now + J.Tap.Ahead or at < now - J.Tap.Behind then
		return false -- fora da janela, do futuro ou velho demais
	end
	local last = taps[#taps]
	if last and at < last.At then
		return false -- fora de ordem
	end
	if round.Kind ~= "Key" and not down then
		return false -- só a chave liga para o soltar
	end
	if round.Kind == "Key" and down == (last ~= nil and last.Down) then
		return false -- apertar o que já está apertado, ou soltar o que não está
	end
	if down then
		for i = #taps, 1, -1 do
			if taps[i].Down then
				return at - taps[i].At >= J.Tap.Gap -- mais de 12 por segundo ninguém faz
			end
		end
	end
	return true
end

---------------------------------------------------------------------
-- O instante: a conta inteira, desde o começo
---------------------------------------------------------------------

local function blank(): State
	return {
		Won = nil, Part = 0, Count = 0, Errors = 0, Marks = {}, Stuck = 0, Ring = nil, Noise = 0, Snore = false, Reach = 0, Eye = "Shut", Holding = false, Caught = false,
	}
end

local function mark(s: State, at: number, name: string, n: number)
	table.insert(s.Marks, { At = at, Name = name, N = n })
end

-- a colher: um anel de cada vez; quem toca fora da hora entorta a colher, e o anel que passa sem toque só dá a vez ao seguinte
local function dig(round: Round, taps: { Tap }, t: number): State
	local s, set = blank(), round.Set
	local close = round.Close :: { number }
	local n, from = 1, 0
	local i = 1
	while true do
		local to = from + (close[n] or set.Close[2])
		local passed = to + set.Window
		local tap = taps[i]
		if tap and tap.At <= t and tap.At <= passed then
			i += 1
			if tap.At >= from then -- antes de o anel nascer, o toque não é nada
				if math.abs(tap.At - to) <= set.Window then
					s.Count += 1
					s.Part = s.Count / set.Hits
					mark(s, tap.At, "Hit", s.Count)
					if s.Count >= set.Hits then
						s.Won = tap.At
						mark(s, tap.At, "Won", s.Count)
						return s
					end
					from = tap.At + set.Rest
				else
					s.Errors += 1
					s.Stuck = tap.At + set.Bend
					mark(s, tap.At, "Miss", s.Errors)
					from = tap.At + set.Bend
				end
				n += 1
			end
		elseif passed < t then
			mark(s, passed, "Pass", n)
			n, from = n + 1, passed + set.Rest
		else
			s.Ring = { From = from, To = to, N = n }
			return s
		end
	end
end

local function snoring(round: Round, at: number): boolean
	for _, span in round.Snores :: { { number } } do
		if at >= span[1] and at < span[2] then
			return true
		end
	end
	return false
end

local function saw(round: Round, taps: { Tap }, t: number): State
	local s, set = blank(), round.Set
	local grain = round.Grain :: { number }
	local all = set.Bars * set.Cuts
	local at, n = 0, 0
	-- o barulho desce sozinho; travado, ele para no vermelho e volta de Back
	local function fall(to: number)
		if to > s.Stuck then
			s.Noise = math.max(0, s.Noise - set.Fall * (to - math.max(at, s.Stuck)))
		end
		at = to
	end
	for _, tap in taps do
		if tap.At > t then
			break
		end
		fall(tap.At)
		if tap.At >= s.Stuck then
			n += 1
			s.Noise += set.Up * grain[(n - 1) % #grain + 1] * (if snoring(round, tap.At) then set.Muffle else 1)
			if s.Noise >= 1 then
				s.Errors += 1
				s.Noise, s.Stuck = set.Back, tap.At + set.Lock
				mark(s, tap.At, "Red", s.Errors)
			else
				s.Count += 1
				s.Part = s.Count / all
				mark(s, tap.At, "Cut", s.Count)
				if s.Count % set.Cuts == 0 then
					mark(s, tap.At, "Bar", s.Count // set.Cuts)
				end
				if s.Count >= all then
					s.Won = tap.At
					mark(s, tap.At, "Won", s.Count)
					break
				end
			end
		end
	end
	if not s.Won then
		fall(t)
	end
	s.Snore = snoring(round, t)
	return s
end

-- a chave: segurando com o olho fechado a vara anda; com o olho aberto (passada a folga Grace), perde Loss e tem de soltar e apertar de novo. Uma
-- bronca por olhada: quem aperta outra vez com ele ainda olhando não perde mais nada, e a vara só anda quando o olho fecha
local function key(round: Round, taps: { Tap }, t: number): State
	local s, set = blank(), round.Set
	local wakes = round.Wakes :: { { Ear: number, Open: number, Shut: number } }
	local at, w = 0, 1
	-- anda de `at` até `to` com a mão como está; devolve true se chegou na chave
	local function run(to: number): boolean
		while at < to do
			local wake = wakes[w]
			local edge = if wake then wake.Open + set.Grace else math.huge
			if wake and at >= wake.Shut then
				w += 1
				s.Caught = false
				continue
			end
			if s.Holding and at < edge then -- o olho ainda fechado
				local stop = math.min(to, edge)
				local need = (1 - s.Reach) * set.Reach
				if at + need <= stop + 1e-9 then
					s.Reach, s.Part, s.Won = 1, 1, at + need
					mark(s, at + need, "Won", 1)
					return true
				end
				s.Reach += (stop - at) / set.Reach
				at = stop
			elseif s.Holding and wake and not s.Caught then -- o olho aberto e a mão na vara
				s.Errors += 1
				s.Reach = math.max(0, s.Reach - set.Loss)
				s.Holding, s.Caught = false, true
				mark(s, at, "Caught", s.Errors)
			else
				at = if wake and wake.Shut < to then math.max(at, wake.Shut) else to
			end
			s.Part = s.Reach
		end
		return false
	end
	for i, tap in taps do
		if tap.At > t or run(tap.At) then
			break
		end
		if tap.Down then
			s.Holding = true
			mark(s, tap.At, "Hold", i)
		else
			if s.Holding then
				mark(s, tap.At, "Free", i)
			end
			s.Holding = false
		end
	end
	if not s.Won then
		run(t)
	end
	for _, wake in wakes do
		if t >= wake.Ear and t < wake.Shut then
			s.Eye = if t < wake.Open then "Ear" else "Open"
		end
	end
	return s
end

local PLAY = { Dig = dig, Saw = saw, Key = key }

function JailRules.Play(round: Round, taps: { Tap }, t: number): State
	return PLAY[round.Kind](round, taps, math.clamp(t, 0, round.Seconds))
end

---------------------------------------------------------------------
-- As colheres, o dinheiro e quando vale
---------------------------------------------------------------------

function JailRules.Spoon(escapes: number): (number, any, number?, any)
	local list = J.Spoons
	local n = 1
	for i, one in list do
		if escapes >= one.Need then
			n = i
		end
	end
	local next = list[n + 1]
	return n, list[n], if next then next.Need - escapes else nil, next
end

function JailRules.Time(escapes: number): number
	local _, spoon = JailRules.Spoon(escapes)
	return J.Seconds + spoon.More
end

function JailRules.Split(amount: number, clean: boolean): (number, number)
	local mine = math.floor(amount * (J.Share + (if clean then J.Clean else 0)) + 1e-6)
	return mine, amount - mine
end

export type Ask = { Escaped: boolean, Racing: boolean, Riding: boolean, Delivered: number, Amount: number, Free: boolean, Jailed: boolean }

function JailRules.May(p: Ask): boolean
	return not p.Jailed and not p.Escaped and not p.Racing and not p.Riding and p.Free and p.Delivered >= 1 and p.Amount >= 2
end

function JailRules.Near(points: { { X: number, Z: number } }, x: number, z: number): number?
	local best, far = nil :: number?, math.huge
	for i, p in points do
		local d = (p.X - x) ^ 2 + (p.Z - z) ^ 2
		if d < far then
			best, far = i, d
		end
	end
	return best
end

return JailRules
