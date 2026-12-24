--[[
	HackRules (ModuleScript em ReplicatedStorage > Shared): as contas das portas trancadas (Config.Hacker). Puro: sem serviços do Roblox,
	testado no Lune. O servidor (Game/Hacker) sorteia, guarda e confere cada rodada com isto; a tela (HackGame) usa as mesmas contas para
	desenhar o ponteiro e as luzes no mesmo relógio (o workspace:GetServerTimeNow()).
	  • HackRules.Of(shopId)                       a tranca desta loja (nil = porta comum)
	  • HackRules.New(kind, level, rng, now, more) uma rodada: kind "Dial", "Lights" ou "Wires"; level = o pistão, do primeiro ao último
	  • HackRules.Answer(round, step, a, b, now)   "next" (certo, falta mais), "won", "wrong", "late", "stale" (não é a da vez, ou cedo
	                                               demais) ou "bad" (lixo). Depois de "won", "wrong" ou "late" a rodada acabou
	  • HackRules.Late(round, now)                 o tempo acabou?
	  • HackRules.View(round)                      o que a tela precisa para desenhar a rodada
	  • HackRules.Pointer(round, at)               onde está o ponteiro (0 a 1) naquele instante
	  • HackRules.Zone(u, y, w)                    "in", "door" ou "out": o lugar da pessoa a partir do meio do vão
	  • HackRules.Pass(before, zone, open)         ela pode estar lá dentro? Porta aberta: sim. Trancada: quem já estava continua até sair
	  • HackRules.Prize(shopId, amount, pistons)   o malote de quem baixou `pistons` pistões
	  • HackRules.Percent(shopId, pistons)         o mesmo em % inteira (o que a tela mostra)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local HackRules = {}

local H = Config.Hacker

export type Round = {
	Kind: string,
	Level: number,
	Start: number, -- quando começa a valer (a tela já apareceu)
	Stop: number,
	Seconds: number,
	Step: number, -- a resposta que se espera agora
	Total: number,
	Done: boolean,
	Bands: { number }?, -- Dial: o meio de cada faixa
	Last: number?, -- Dial: a hora da batida anterior
	Order: { number }?, -- Lights: a sequência
	Top: { number }?, -- Wires: o tipo de cada fio, da esquerda para a direita
	Bottom: { number }?, -- e o de cada encaixe
	Linked: { [number]: boolean }?, -- os fios já ligados
}

local function number_(x: any): number?
	return if type(x) == "number" and x == x and math.abs(x) < math.huge then x else nil
end

function HackRules.Of(shopId: any): any
	return if type(shopId) == "string" then H.Shops[shopId] else nil
end

-- o valor da lista para este pistão (o último vale para os que passarem do fim)
local function at(list: { number }, level: number): number
	return list[math.clamp(level, 1, #list)]
end

---------------------------------------------------------------------
-- As rodadas
---------------------------------------------------------------------

function HackRules.New(kind: string, level: number, rng: any, now: number, more: number?): Round
	local g = H[kind]
	local round: Round = { Kind = kind, Level = level, Start = now + H.Lead, Stop = 0, Seconds = g.Seconds + (more or 0), Step = 1, Total = 1, Done = false }
	local begin = round.Start
	if kind == "Dial" then
		round.Total = at(g.Hits, level)
		round.Last = 0
		local bands, half = {}, at(g.Band, level) / 2
		for i = 1, round.Total do
			-- longe da ponta e longe da faixa anterior: nunca duas batidas no mesmo lugar
			local c
			repeat
				c = half + 0.04 + rng:NextFloat() * (1 - 2 * half - 0.08)
			until i == 1 or math.abs(c - bands[i - 1]) > 2 * half
			bands[i] = c
		end
		round.Bands = bands
	elseif kind == "Lights" then
		round.Total = at(g.Length, level)
		local order = {}
		for i = 1, round.Total do
			local pad
			repeat
				pad = rng:NextInt(1, g.Pads)
			until pad ~= order[i - 1] -- a mesma luz duas vezes seguidas parece uma só
			order[i] = pad
		end
		round.Order = order
		begin += round.Total * (g.Flash + g.Rest) -- o tempo só conta depois que as luzes terminam de piscar
	else
		round.Total = at(g.Count, level)
		local kinds = {}
		for i = 1, g.Kinds do
			kinds[i] = i
		end
		rng:Shuffle(kinds)
		local top = table.move(kinds, 1, round.Total, 1, {})
		local bottom = table.clone(top)
		local straight
		repeat -- nunca todos em pé: ao menos um fio cruza
			rng:Shuffle(bottom)
			straight = true
			for i, k in top do
				straight = straight and bottom[i] == k
			end
		until not straight
		round.Top, round.Bottom, round.Linked = top, bottom, {}
	end
	round.Stop = begin + round.Seconds
	return round
end

-- o ponteiro vai de 0 a 1 e volta, Sweep s para cada lado
function HackRules.Pointer(round: Round, t: number): number
	local sweep = at(H.Dial.Sweep, round.Level)
	local phase = (math.max(0, t - round.Start) / sweep) % 2
	return if phase <= 1 then phase else 2 - phase
end

function HackRules.Late(round: Round, now: number): boolean
	return not round.Done and now > round.Stop + H.Slack
end

-- a hora em que as luzes acabam de piscar e já dá para repetir
function HackRules.ShownAt(round: Round): number
	return round.Stop - round.Seconds
end

local function check(round: Round, a: number, b: number?, now: number): (string, boolean)
	if round.Kind == "Dial" then
		-- a = a hora do toque, no relógio do servidor: o ponteiro da tela não espera a rede
		local g = H.Dial
		if a > now + 0.25 or a < now - g.Early or a < round.Start or a - (round.Last or 0) < g.Gap then
			return "stale", false
		end
		if a > round.Stop then
			return "late", false
		end
		round.Last = a
		local off = math.abs(HackRules.Pointer(round, a) - (round.Bands :: { number })[round.Step])
		return "", off <= at(g.Band, round.Level) / 2 + g.Slop
	elseif round.Kind == "Lights" then
		if now < HackRules.ShownAt(round) - H.Slack then
			return "stale", false -- respondeu antes de as luzes acabarem
		end
		return "", a == (round.Order :: { number })[round.Step]
	end
	-- fio a no encaixe b
	local top, bottom, linked = round.Top :: { number }, round.Bottom :: { number }, round.Linked :: { [number]: boolean }
	if not (b and top[a] and bottom[b]) then
		return "bad", false
	end
	if linked[a] then
		return "stale", false
	end
	local ok = top[a] == bottom[b]
	if ok then
		linked[a] = true
	end
	return "", ok
end

function HackRules.Answer(round: Round, step: any, a: any, b: any, now: number): string
	if round.Done then
		return "stale"
	end
	local s, first, second = number_(step), number_(a), number_(b)
	if not s or not first or (b ~= nil and not second) then
		return "bad"
	end
	if HackRules.Late(round, now) then
		round.Done = true
		return "late"
	end
	if s ~= round.Step then
		return "stale"
	end
	local early, ok = check(round, first, second, now)
	if early == "late" then
		round.Done = true
		return "late"
	elseif early ~= "" then
		return early
	end
	if not ok then
		round.Done = true
		return "wrong"
	end
	if round.Step >= round.Total then
		round.Done = true
		return "won"
	end
	round.Step += 1
	return "next"
end

function HackRules.View(round: Round): { [string]: any }
	return {
		kind = round.Kind, level = round.Level, start = round.Start, stop = round.Stop, seconds = round.Seconds, total = round.Total,
		bands = round.Bands, order = round.Order, top = round.Top, bottom = round.Bottom,
	}
end

---------------------------------------------------------------------
-- Quem está dentro
---------------------------------------------------------------------

local function between(x: number, range: { number }): boolean
	return x >= range[1] and x <= range[2]
end

function HackRules.Zone(u: number, y: number, w: number): string
	if math.abs(u) <= H.Doorway.U and between(w, H.Doorway.W) then
		return "door"
	end
	return if math.abs(u) <= H.Inside.U and between(w, H.Inside.W) and between(y, H.Inside.Y) then "in" else "out"
end

function HackRules.Pass(before: boolean, zone: string, open: boolean): boolean
	return open or (before and zone ~= "out")
end

---------------------------------------------------------------------
-- O prêmio
---------------------------------------------------------------------

function HackRules.Prize(shopId: string, amount: number, pistons: number): number
	local def = HackRules.Of(shopId)
	local n = if def then math.clamp(pistons, 0, def.Pistons) else 0
	return if n > 0 then math.floor(amount * (1 + def.Bonus * n) + 0.5) else amount
end

function HackRules.Percent(shopId: string, pistons: number): number
	local def = HackRules.Of(shopId)
	return if def then math.floor(def.Bonus * math.clamp(pistons, 0, def.Pistons) * 100 + 0.5) else 0
end

return HackRules
