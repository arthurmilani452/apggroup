--[[
	RaceRules (ModuleScript em ReplicatedStorage > Shared): a CORRIDA DO CAMBURÃO (Config.Race), sem serviços do Roblox (testado no Lune: race_spec).
	O servidor (Game/Race) decide com estas contas e a tela (RaceScreen, RaceScene, RaceFX) desenha com as mesmas. `now` é sempre o relógio do
	servidor (Workspace:GetServerTimeNow): duas pessoas veem o mesmo segundo, e quem entra no meio vê a conta certa, sem nada na rede.
	  A hora:   RaceRules.Next(now)            - a próxima corrida (sempre depois de agora)
	            RaceRules.At(now)              - a corrida que está valendo: quando começou (nil = nenhuma)
	            RaceRules.Long()               - quanto ela ocupa, no máximo: a cena, o 3, 2, 1, o limite, o pódio e os pórticos murchando
	            RaceRules.Go(start) / Over(start) - o JÁ! de quem sai primeiro / o fim do limite
	  As contagens:
	            RaceRules.Eta(now, next)       - segundos inteiros até a próxima (a placa da praça, o cartão e o celular)
	            RaceRules.Card(now, next) / Ticks(now, next) - é hora do cartãozinho? / do tique dos últimos segundos?
	            RaceRules.Count(now, go)       - o número da largada: 3, 2, 1, 0 = JÁ!, nil = nada
	            RaceRules.Out(now, go)         - "VOCÊ SAI EM n", antes do 3, 2, 1 da pessoa (nil = já é a hora dele)
	            RaceRules.Edge(wait)           - a vantagem que ela dá, em segundos inteiros (nil = nem se sente)
	            RaceRules.Last(now, start)     - os últimos segundos do limite, para trás (nil = ainda não)
	            RaceRules.Clock(seconds) "4:32" / RaceRules.Watch(seconds, lang) "0:23,4"
	            RaceRules.Show(now, me)        - tudo que a tela de uma pessoa mostra neste instante: nunca mais de um aviso grande por vez
	            RaceRules.Air(now, at, over)   - quanto ar tem o pórtico (1 = cheio): enche no começo da corrida e murcha no fim
	            RaceRules.Detour(x, z, air)    - por onde passa quem anda na calçada enquanto o pé do pórtico está nela
	  O percurso: RaceRules.Run(speed)         - segundos para fazer tudo nesta velocidade
	            RaceRules.Fastest()            - tempo menor que este não existe
	            RaceRules.Spot(i, n)           - x, z do lugar i na largada
	            RaceRules.Waits(speeds)        - quanto cada um espera depois do JÁ! (a largada por vez)
	            RaceRules.Bottles(start)       - as garrafinhas desta corrida: { { Id, X, Z } }
	            RaceRules.Marks()              - o X das passagens (a divisa de cada zona), para o fantasma
	  O corredor: RaceRules.New(speed, go, x, z, now)
	            RaceRules.From(now, go)        - a partir de quando o servidor olha onde ele está (a perua acabou de levá-lo)
	            RaceRules.See(r, x, z, now, bottles) - o servidor olhou: { Bottle?, Finish?, Out? }. Nunca aceita mais do que as pernas dele dão
	            RaceRules.Push(r, press, now, ping?) - o toque da arrancada: "hit", "early", "late"; nil = já usou a chance dele
	            RaceRules.Times(r, now)        - o empurrão de agora (1 = nenhum)
	            RaceRules.Joined(r)            - correu o bastante para valer a participação?
	            RaceRules.Back(r)              - desistiu agora: a perua o leva de volta para onde o pegou?
	            RaceRules.Waiting(list, now)   - ainda vem alguém correndo de verdade?
	            RaceRules.Rank(list)           - dá os lugares, por quem cruzou primeiro; devolve quantos ganharam lugar agora
	  O prêmio: RaceRules.Prize(place, beat, runs) - em minutos da máquina (place nil = participou; runs = quantas ele já correu hoje)
	            RaceRules.Money(minutes, income)
	  O dia:    RaceRules.Day(now) / Until(now) - o dia de Brasília, e quantos segundos faltam para ele virar
	            RaceRules.Runs(save, day) / Note(save, day, time?) - quantas hoje / anota esta: devolve quantas antes dela e se bateu o próprio tempo
	            RaceRules.Better(old, new)     - o recorde novo, se for melhor (nil = fica o que está)
	            RaceRules.Ghost(entry, t)      - o X do fantasma do recorde t segundos depois da saída (nil = já chegou)
	  RaceRules.Refuse(state)                  - por que esta pessoa não pode entrar (a chave do aviso) ou nil
]]
local Config = require(script.Parent.Config)
local MissionRules = require(script.Parent.MissionRules)
local Rng = require(script.Parent.Rng)
local TreadmillRules = require(script.Parent.TreadmillRules)

local RaceRules = {}

local C = Config.Race
local LONG = C.From - C.To

export type Bottle = { Id: number, X: number, Z: number }
export type Boost = { At: number, Until: number, Times: number }
export type Runner = {
	Speed: number, Go: number, -- a velocidade da esteira e a hora de ele sair
	X: number, Z: number, At: number, -- onde e quando o servidor o viu por último
	Ran: number, -- até onde as pernas dele podiam ter chegado, com os empurrões
	Best: number, Moved: number, -- o mais longe que já foi, e quando andou pela última vez
	Boosts: { Boost }, Taken: { [number]: boolean }, Pressed: boolean,
	Splits: { number }, -- o tempo dele em cada passagem
	Time: number?, Cross: number?, Place: number?, -- o tempo oficial, a hora em que cruzou e o lugar
	Out: string?, -- saiu da corrida: "fast" (trapaça), "left", "died"
}
export type Seen = { Bottle: number?, Finish: boolean?, Out: string? }
export type Entry = { Time: number, Id: number, Splits: { number }? }
-- a pessoa, para a tela: In = a corrida em que tem lugar (RaceIn); At = a que está valendo (RaceAt); Go = a hora de ela sair (RaceGo; nil = não corre);
-- Free = pode ver o convite agora (passou da lição, sem malote, sem polícia, sem cena na tela)
export type Me = { In: number?, At: number?, Go: number?, Free: boolean? }
export type Shown = {
	Big: string?, Number: number?, -- o aviso do meio: "count" (3, 2, 1, 0 = JÁ!) ou "out" (VOCÊ SAI EM n)
	Card: number?, Signed: boolean, Tick: boolean, -- o cartão do canto: segundos que faltam, se já tem lugar, e se o número já pula
	Watch: number?, Last: number?, -- correndo: o próprio tempo, e os últimos segundos do limite para trás
}

local function finite(n: any): boolean
	return type(n) == "number" and n == n and math.abs(n) ~= math.huge
end

local function tenths(n: number): number
	return math.floor(n * 10 + 0.5) / 10
end

---------------------------------------------------------------------
-- A hora e as contagens
---------------------------------------------------------------------

function RaceRules.Next(now: number): number
	return (math.floor((now - C.Offset) / C.Every) + 1) * C.Every + C.Offset
end

function RaceRules.Long(): number
	return C.Line + C.Count + C.Limit + C.Podium.Wait + C.Podium.Time + C.Fold
end

function RaceRules.At(now: number): number?
	local start = RaceRules.Next(now) - C.Every
	return if now - start < RaceRules.Long() then start else nil
end

function RaceRules.Go(start: number): number
	return start + C.Line + C.Count
end

function RaceRules.Over(start: number): number
	return RaceRules.Go(start) + C.Limit
end

function RaceRules.Eta(now: number, next: number): number
	return math.max(0, math.ceil(next - now))
end

function RaceRules.Card(now: number, next: number): boolean
	return next > now and next - now <= C.Card
end

function RaceRules.Ticks(now: number, next: number): boolean
	return next > now and next - now <= C.Tick
end

function RaceRules.Count(now: number, go: number): number?
	local left = go - now
	if left > C.Count or left <= -1 then
		return nil
	end
	return math.max(0, math.ceil(left))
end

function RaceRules.Out(now: number, go: number): number?
	local left = go - now
	return if left > C.Count then math.ceil(left) else nil
end

function RaceRules.Edge(wait: number): number?
	local whole = math.floor(wait + 0.5)
	return if whole >= 1 then whole else nil
end

function RaceRules.Last(now: number, start: number): number?
	local left = RaceRules.Over(start) - now
	return if left > 0 and left <= C.Red then math.ceil(left) else nil
end

function RaceRules.Clock(seconds: number): string
	local whole = math.max(0, math.floor(seconds))
	return string.format("%d:%02d", whole // 60, whole % 60)
end

function RaceRules.Watch(seconds: number, lang: string?): string
	-- o tempo oficial já vem em décimos (31,2 é 31,19999... no computador): a folga não deixa cair um décimo na conta
	local all = math.max(0, math.floor(seconds * 10 + 1e-6))
	return string.format("%d:%02d%s%d", all // 600, all // 10 % 60, if lang == "en" then "." else ",", all % 10)
end

function RaceRules.Show(now: number, me: Me): Shown
	local shown: Shown = { Signed = false, Tick = false }
	if me.Go and me.At then
		local count, out = RaceRules.Count(now, me.Go), RaceRules.Out(now, me.Go)
		if count then
			shown.Big, shown.Number = "count", count
		elseif out and now >= RaceRules.Go(me.At) - C.Count then -- os outros já estão no 3, 2, 1: o dele ainda não
			shown.Big, shown.Number = "out", out
		end
		if now >= me.Go then
			shown.Watch, shown.Last = now - me.Go, RaceRules.Last(now, me.At)
		end
		return shown
	end
	local next = RaceRules.Next(now)
	if me.Free and RaceRules.Card(now, next) then
		shown.Card, shown.Signed, shown.Tick = RaceRules.Eta(now, next), me.In == next, RaceRules.Ticks(now, next)
	end
	return shown
end

---------------------------------------------------------------------
-- O percurso
---------------------------------------------------------------------

function RaceRules.Run(speed: number): number
	return LONG / speed
end

function RaceRules.Fastest(): number
	return LONG / (TreadmillRules.Speed(Config.Treadmill.MaxLevel) * math.max(C.Dash.Times, C.Bottle.Times))
end

function RaceRules.Spot(i: number, n: number): (number, number)
	local G = C.Grid
	local row = (i - 1) // G.PerRow
	local inRow = math.min(G.PerRow, n - row * G.PerRow)
	return C.From + G.Behind + row * G.Back, ((i - 1) % G.PerRow - (inRow - 1) / 2) * G.Gap
end

function RaceRules.Waits(speeds: { number }): { number }
	local slowest = 0
	for _, speed in speeds do
		slowest = math.max(slowest, RaceRules.Run(speed))
	end
	local waits = {}
	for i, speed in speeds do
		waits[i] = math.min(C.Handicap.Most, math.floor((slowest - RaceRules.Run(speed)) * C.Handicap.Share * 10) / 10)
	end
	return waits
end

function RaceRules.Bottles(start: number): { Bottle }
	local B, Map = C.Bottle, Config.Map
	local rng = Rng.new(Rng.Hash("garrafinhas#" .. math.floor(start / C.Every)), 5)
	local list: { Bottle } = {}
	local last = math.floor((C.From - Map.AvenueStartX) / Map.ZoneLength) + 1
	for zone = last, 1, -1 do -- da largada para a chegada
		for k = #B.Rows, 1, -1 do
			local lanes = rng:Shuffle(table.clone(B.Lanes))
			for i = 1, B.PerRow do
				table.insert(list, { Id = #list + 1, X = Map.AvenueStartX + (zone - 1 + B.Rows[k]) * Map.ZoneLength, Z = lanes[i] })
			end
		end
	end
	return list
end

-- enche devagar e depois de uma vez, passando um pouco do ponto, como balão, e volta; na hora de ir embora, o ar sai todo
function RaceRules.Air(now: number, at: number, over: number?): number
	local A = C.Arch
	local t = math.clamp((now - at) / A.Time, 0, 1)
	local u = t * t * (3 - 2 * t) - 1
	local air = 1 + (A.Over + 1) * u ^ 3 + A.Over * u ^ 2
	if over then
		local v = math.clamp((now - over) / C.Fold, 0, 1)
		air *= 1 - v * v * (3 - 2 * v)
	end
	return math.max(A.Flat, air)
end

-- o pé do pórtico pisa na calçada: quem anda por ela passa por fora dele, fazendo uma curva aberta (nunca um degrau no caminho)
function RaceRules.Detour(x: number, z: number, air: number?): number
	local A = C.Arch
	local near = math.min(math.abs(x - C.From), math.abs(x - C.To))
	if near >= A.Foot + A.Curve or math.abs(z) < A.Inside or math.abs(z) >= A.Outside then
		return z
	end
	local k = 1 - math.clamp((near - A.Foot) / A.Curve, 0, 1)
	k = k * k * (3 - 2 * k)
	return z + (math.sign(z) * A.Outside - z) * k * (air or 1)
end

function RaceRules.Marks(): { number }
	local Map = Config.Map
	local marks = {}
	for zone = math.floor((C.From - Map.AvenueStartX) / Map.ZoneLength), 1, -1 do
		table.insert(marks, Map.AvenueStartX + zone * Map.ZoneLength)
	end
	return marks
end

local MARKS = RaceRules.Marks()

---------------------------------------------------------------------
-- O corredor
---------------------------------------------------------------------

function RaceRules.New(speed: number, go: number, x: number, z: number, now: number): Runner
	return { Speed = speed, Go = go, X = x, Z = z, At = now, Ran = 0, Best = 0, Moved = go, Boosts = {}, Taken = {}, Pressed = false, Splits = {} }
end

-- a perua leva a pessoa, mas uma posição antiga ainda pode chegar do aparelho dela (num celular lento, por mais de um segundo): até perto da vez dele
-- ninguém confere onde ele está. Na vez, quem não estiver na linha está fora
function RaceRules.From(now: number, go: number): number
	return math.max(now + C.Settle, go - C.Settle)
end

function RaceRules.Times(r: Runner, now: number): number
	local best = 1
	for _, b in r.Boosts do
		if now >= b.At and now < b.Until then
			best = math.max(best, b.Times)
		end
	end
	return best
end

-- quanto as pernas dele andam de `from` a `to`: a velocidade da esteira, com o maior empurrão de cada pedaço
local function reach(r: Runner, from: number, to: number): number
	local at = math.max(from, r.Go)
	if to <= at then
		return 0
	end
	local cuts = { to }
	for _, b in r.Boosts do
		for _, edge in { b.At, b.Until } do
			if edge > at and edge < to then
				table.insert(cuts, edge)
			end
		end
	end
	table.sort(cuts)
	local sum = 0
	for _, cut in cuts do
		sum += (cut - at) * r.Speed * RaceRules.Times(r, (at + cut) / 2)
		at = cut
	end
	return sum
end

local function boost(r: Runner, at: number, times: number, seconds: number)
	for i = #r.Boosts, 1, -1 do -- os que já acabaram antes do último olhar não contam mais para nada
		if r.Boosts[i].Until <= r.At then
			table.remove(r.Boosts, i)
		end
	end
	table.insert(r.Boosts, { At = at, Until = at + seconds, Times = times })
end

-- a distância do ponto ao pedaço de rua que ele andou desde o último olhar
local function gap(ax: number, az: number, bx: number, bz: number, px: number, pz: number): number
	local dx, dz = bx - ax, bz - az
	local long = dx * dx + dz * dz
	local k = if long > 0 then math.clamp(((px - ax) * dx + (pz - az) * dz) / long, 0, 1) else 0
	return math.sqrt((ax + dx * k - px) ^ 2 + (az + dz * k - pz) ^ 2)
end

function RaceRules.See(r: Runner, x: number, z: number, now: number, bottles: { Bottle }): Seen
	local seen: Seen = {}
	if r.Out or r.Time or not (finite(x) and finite(z)) or now <= r.At then
		seen.Out = r.Out
		return seen
	end
	local was, wasX, wasZ, ran = r.At, r.X, r.Z, r.Ran
	r.Ran += reach(r, was, now)
	r.At, r.X, r.Z = now, x, z
	local far = C.From - x
	if far > r.Ran + C.Slack then
		r.Out = "fast" -- ninguém corre isso: pulou de lugar, saiu antes da vez ou mexeu na velocidade
		seen.Out = r.Out
		return seen
	end
	if far >= r.Best + 1 then
		r.Best, r.Moved = far, now
	end
	-- em que momento ele passou por um X, entre um olhar e outro
	local function when(at: number): number
		return if wasX > at and wasX > x then was + (now - was) * (wasX - at) / (wasX - x) else was
	end
	while #r.Splits < #MARKS and x <= MARKS[#r.Splits + 1] do
		table.insert(r.Splits, tenths(math.max(0, when(MARKS[#r.Splits + 1]) - r.Go)))
	end
	if now >= r.Go then
		for _, b in bottles do
			if not r.Taken[b.Id] and gap(wasX, wasZ, x, z, b.X, b.Z) <= C.Bottle.Reach then
				r.Taken[b.Id] = true
				seen.Bottle = b.Id
				boost(r, now, C.Bottle.Times, C.Bottle.Seconds)
				break
			end
		end
	end
	-- cruzou, e as pernas dele já davam para isso (quem aparece antes delas espera na linha)
	local enough = LONG - C.Loose
	if far >= LONG and r.Ran >= enough then
		local cross = when(C.To)
		if ran < enough then
			cross = math.max(cross, was + (now - was) * (enough - ran) / (r.Ran - ran))
		end
		r.Cross, r.Time = cross, tenths(cross - r.Go)
		seen.Finish = true
	end
	return seen
end

function RaceRules.Push(r: Runner, press: any, now: number, ping: any): string?
	if r.Pressed or r.Out or r.Time then
		return nil
	end
	r.Pressed = true
	local D = C.Dash
	-- a hora do toque quem diz é a tela da pessoa; ela só vale se o aviso chegou logo depois. Rede lenta: vale o ping que o servidor mediu
	local lag = if finite(ping) then math.clamp(ping + 0.1, D.Lag, D.Most) else D.Lag
	if not finite(press) or press > now + 0.1 or now - press > lag or press > r.Go + D.Late then
		return "late"
	elseif press < r.Go - D.Early then
		return "early"
	end
	boost(r, math.max(now, r.Go), D.Times, D.Seconds)
	return "hit"
end

function RaceRules.Joined(r: Runner): boolean
	return r.Best >= LONG * C.Prize.JoinPart
end

-- quem desiste sem ter corrido de verdade volta para onde estava: a perua não é carona para o fim da avenida
function RaceRules.Back(r: Runner): boolean
	return not RaceRules.Joined(r)
end

function RaceRules.Waiting(list: { Runner }, now: number): boolean
	for _, r in list do
		if not r.Time and not r.Out and now - r.Moved <= C.Stall then
			return true
		end
	end
	return false
end

function RaceRules.Rank(list: { Runner }): number
	local taken, new = 0, {}
	for _, r in list do
		if r.Place then
			taken = math.max(taken, r.Place)
		elseif r.Cross and r.Time then
			table.insert(new, r)
		end
	end
	table.sort(new, function(a, b)
		if a.Cross ~= b.Cross then
			return a.Cross < b.Cross
		end
		return a.Time < b.Time
	end)
	for i, r in new do
		r.Place = taken + i
	end
	return #new
end

---------------------------------------------------------------------
-- O prêmio e o dia
---------------------------------------------------------------------

function RaceRules.Prize(place: number?, beat: boolean, runs: number): number
	local P = C.Prize
	local minutes = if place == nil then P.Join else (P.Places[place] or P.Finish) + (if beat then P.Own else 0)
	return minutes * (if runs < P.Full then 1 else P.Rest)
end

function RaceRules.Money(minutes: number, income: number): number
	return math.floor(minutes * 60 * income + 0.5)
end

function RaceRules.Day(now: number): number
	return MissionRules.Day(Config.Missions, now)
end

function RaceRules.Until(now: number): number
	return MissionRules.NextAt(Config.Missions, now) - now
end

function RaceRules.Runs(save: any, day: number): number
	local runs = if save.Day == day then save.Runs else 0
	return if finite(runs) then math.max(0, math.floor(runs)) else 0
end

function RaceRules.Note(save: any, day: number, time: number?): (number, boolean)
	local runs = RaceRules.Runs(save, day)
	local best = if finite(save.Best) and save.Best > 0 then save.Best else 0
	local beat = time ~= nil and best > 0 and time < best
	save.Day, save.Runs = day, runs + 1
	save.Best = if time and (best == 0 or time < best) then time else best
	return runs, beat
end

local function valid(entry: any): boolean
	return type(entry) == "table" and finite(entry.Id) and finite(entry.Time) and entry.Time >= RaceRules.Fastest() and entry.Time <= C.Limit
end

function RaceRules.Better(old: any, new: any): Entry?
	if not valid(new) then
		return nil
	end
	return if not valid(old) or new.Time < old.Time then new else nil
end

function RaceRules.Ghost(entry: Entry, t: number): number?
	if t > entry.Time then
		return nil
	end
	local xs, ts = { C.From }, { 0 }
	if type(entry.Splits) == "table" and #entry.Splits == #MARKS then
		for i, mark in MARKS do
			local at = entry.Splits[i]
			if not finite(at) or at <= ts[#ts] or at >= entry.Time then -- estragado: sobra o ritmo médio
				xs, ts = { C.From }, { 0 }
				break
			end
			table.insert(xs, mark)
			table.insert(ts, at)
		end
	end
	table.insert(xs, C.To)
	table.insert(ts, entry.Time)
	for i = 2, #ts do
		if t <= ts[i] then
			return xs[i - 1] + (xs[i] - xs[i - 1]) * math.max(0, t - ts[i - 1]) / (ts[i] - ts[i - 1])
		end
	end
	return C.To
end

---------------------------------------------------------------------
-- Quem pode entrar
---------------------------------------------------------------------

local REASONS = {
	{ "Learning", "RACE_NO_LEARNING" }, -- ainda está na lição
	{ "Down", "RACE_NO_DOWN" }, -- tonto, sem personagem
	{ "Carrying", "RACE_NO_CARRYING" },
	{ "Chased", "RACE_NO_CHASED" },
	{ "Invading", "RACE_NO_INVADING" },
	{ "Busy", "RACE_NO_BUSY" }, -- na tirolesa, escondido, no cofre de alguém
}

function RaceRules.Refuse(state: { [string]: boolean }): string?
	for _, row in REASONS do
		if state[row[1]] then
			return row[2]
		end
	end
	return nil
end

return RaceRules
