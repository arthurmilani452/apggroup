--[[
	ArmoredRules (ModuleScript em ReplicatedStorage > Shared): o carro-forte (Config.Armored), sem serviços do Roblox (testado no Lune). O servidor
	(Game/Armored) anda com o estado e a tela (StarterPlayerScripts/ArmoredTruck) desenha com as mesmas contas.
	  A hora: ArmoredRules.Next(now)          - a próxima saída, pelo relógio do servidor
	  O caminho, por quanto ele já andou (s):
	          ArmoredRules.At(s)              - x, z, e para onde aponta (ux, uz)
	          ArmoredRules.ParkAt() / End()   - o s da vaga na praça / de volta atrás do portão
	          ArmoredRules.Eta(s)             - quanto falta, andando no ritmo dele, até parar na praça
	          ArmoredRules.Local(s, x, z)     - o ponto visto do carro: quanto à frente do meio e quanto de lado (positivo = direita)
	          ArmoredRules.Gap(s, x, z)       - gente na mão dele: a quantos studs do para-choque (nil = fora do caminho)
	          ArmoredRules.Back(s)            - o mesmo, na volta: até sumir atrás do portão
	  O estado (uma saída): ArmoredRules.New(now) -> { Phase, S, V, Start, Since, Life, Hits }; Phase: "roll" (na rua), "parked" (na praça), "cash"
	  (estourado) e "leave" (indo embora)
	          ArmoredRules.Tick(run, dt, now, gap)           - anda (gap = quem está na frente, em studs); devolve "parked", "leave" ou "gone" quando muda.
	          Ninguém o segura na rua: C.Out segundos depois de sair ele já sumiu
	          ArmoredRules.Strike(run, id, weapon, damage, now) - uma pancada: devolve true se contou e true se foi ela que estourou
	          ArmoredRules.Stage(life)        - o amassado: 0 (novo) a 3
	          ArmoredRules.Top(run)           - quem mais bateu: em segundos de pancada, para a arma fraca disputar de igual para igual
	  O prêmio: ArmoredRules.Zone(weapons)    - a zona da pessoa: a da loja grande mais longe que a arma dela já encara
	          ArmoredRules.Prize(weapons, top) - as notas dela: { Values, Gold }
	          ArmoredRules.Spots(seed, count) - onde elas caem, em volta das portas de trás
]]
local Config = require(script.Parent.Config)
local HeistBook = require(script.Parent.HeistBook)
local NoteRules = require(script.Parent.NoteRules)

local ArmoredRules = {}

local C = Config.Armored
local P, V = C.Path, C.Speed

export type Run = {
	Phase: string, S: number, V: number, Start: number, Since: number, -- Start = quando saiu; Since = quando entrou nesta fase
	Life: number, Wait: number, -- Wait = há quanto tempo tem gente na frente
	Hits: { [number]: { Seconds: number, Count: number, Last: number, Rate: number } },
}

function ArmoredRules.Next(now: number): number
	return (math.floor((now - C.Offset) / C.Every) + 1) * C.Every + C.Offset
end

---------------------------------------------------------------------
-- O caminho
---------------------------------------------------------------------

local PARK = P.Gate - P.Park
local ARC = math.pi * P.Turn
local BACK = P.Turn * 2 - P.BayZ -- a mão da volta: o outro lado da meia-volta
local END = PARK + ARC + P.Gate - P.Park

local function smooth(k: number): number
	local t = math.clamp(k, 0, 1)
	return t * t * (3 - 2 * t)
end

function ArmoredRules.ParkAt(): number
	return PARK
end

function ArmoredRules.End(): number
	return END
end

local function spot(s: number): (number, number)
	if s <= PARK then
		local x = P.Gate - math.max(s, 0)
		local lane = -P.Lane * smooth((P.Clear - x) / (P.Clear - P.Merge))
		return x, lane - (P.BayZ - P.Lane) * smooth((P.Mouth - x) / (P.Mouth - P.Bay))
	elseif s <= PARK + ARC then
		local turn = (s - PARK) / P.Turn
		return P.Park - P.Turn * math.sin(turn), -P.BayZ + P.Turn * (1 - math.cos(turn))
	end
	local x = math.min(P.Park + s - PARK - ARC, P.Gate)
	return x, BACK * (1 - smooth((x - P.Merge) / (P.Clear - P.Merge)))
end

function ArmoredRules.At(s: number): (number, number, number, number)
	local x, z = spot(s)
	-- na vaga ele está reto: a amostra não entra na curva de saída
	local ax, az = spot(math.max(s - 0.4, if s > PARK then PARK else 0))
	local bx, bz = spot(math.min(s + 0.4, if s <= PARK then PARK else END))
	local long = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	if long < 1e-6 then
		return x, z, 1, 0
	end
	return x, z, (bx - ax) / long, (bz - az) / long
end

function ArmoredRules.Local(s: number, x: number, z: number): (number, number)
	local cx, cz, ux, uz = ArmoredRules.At(s)
	local dx, dz = x - cx, z - cz
	return dx * ux + dz * uz, dz * ux - dx * uz
end

-- gente na mão dele: a quantos studs do para-choque; nil = fora do caminho
function ArmoredRules.Gap(s: number, x: number, z: number): number?
	local front, side = ArmoredRules.Local(s, x, z)
	local gap = front - C.Size.Long / 2
	return if gap > -1.5 and math.abs(side) < C.Ahead.Half then gap else nil
end

-- a velocidade que ele quer ter ali: devagar no portão e na volta, e freando para a vaga
local function cruise(s: number): number
	if s < PARK then
		local want = if s < V.GateLong then V.Gate else V.Road
		return math.max(math.min(want, math.sqrt(2 * V.Down * 0.8 * (PARK - s))), 0.6)
	elseif s < PARK + ARC then
		return V.Turn
	end
	return if s > END - V.GateLong then V.Gate * 2 else V.Home
end

local function drive(s: number, v: number, want: number, dt: number): (number, number)
	local speed = if want > v then math.min(v + V.Up * dt, want) else math.max(v - V.Down * dt, want)
	return s + speed * dt, speed
end

-- um pedaço do caminho no ritmo dele, medido uma vez: o tempo em cada stud
local function measure(from: number, to: number): { number }
	local clockAt: { number } = {}
	local s, v, t = from, 0, 0
	while s < to do
		while #clockAt <= s - from do -- a mais de 20 studs/s, um passo de 0,05 s anda mais de 1 stud
			table.insert(clockAt, t)
		end
		s, v = drive(s, v, cruise(s), 0.05)
		t += 0.05
	end
	table.insert(clockAt, t)
	return clockAt
end

local going, coming = measure(0, PARK), measure(PARK, END)

function ArmoredRules.Eta(s: number): number
	return if s >= PARK then 0 else going[#going] - going[math.clamp(math.floor(s) + 1, 1, #going)]
end

function ArmoredRules.Back(s: number): number
	return coming[#coming] - coming[math.clamp(math.floor(s - PARK) + 1, 1, #coming)]
end

---------------------------------------------------------------------
-- O estado de uma saída
---------------------------------------------------------------------

function ArmoredRules.New(now: number): Run
	return { Phase = "roll", S = 0, V = 0, Start = now, Since = now, Life = 1, Wait = 0, Hits = {} }
end

local function enter(run: Run, phase: string, now: number): string
	run.Phase, run.Since, run.Wait = phase, now, 0
	return phase
end

-- já gastou toda a folga com gente na frente? Daqui em diante o tempo só dá para a viagem e a pausa inteira
local function tight(run: Run, now: number): boolean
	local need = ArmoredRules.Back(run.S) + (if run.Phase == "roll" then ArmoredRules.Eta(run.S) + C.Stay + C.Cash else 0)
	return now + need + C.Spare >= run.Start + C.Out
end

function ArmoredRules.Tick(run: Run, dt: number, now: number, gap: number?): string?
	if now - run.Start >= C.Out then
		return "gone"
	elseif run.Phase == "parked" then
		return if now - run.Since >= C.Stay then enter(run, "leave", now) else nil
	elseif run.Phase == "cash" then
		return if now - run.Since >= C.Cash then enter(run, "leave", now) else nil
	end
	local want = cruise(run.S)
	if gap and tight(run, now) then
		gap = nil -- a tela de quem está na frente põe o boneco de lado; ele não derruba nem machuca
	end
	if gap and gap < C.Ahead.Long then
		run.Wait += dt
		want = math.min(want, if run.Wait < C.Ahead.Patience then V.Crawl else V.Push)
	else
		run.Wait = 0
		if gap then -- vê a pessoa de longe e freia a tempo de parar antes dela
			want = math.min(want, math.sqrt(V.Crawl ^ 2 + 2 * V.Down * 0.8 * (gap - C.Ahead.Long)))
		end
	end
	run.S, run.V = drive(run.S, run.V, want, dt)
	if run.Phase == "roll" and run.S >= PARK then
		run.S, run.V = PARK, 0
		return enter(run, "parked", now)
	elseif run.S >= END then
		run.S = END
		return "gone"
	end
	return nil
end

-- o ritmo de uma arma batendo sem parar: segundos por pancada e dano por segundo
local function pace(weapon: string): (number, number)
	local def = (Config.Weapons :: any)[weapon]
	local seconds = def.Cooldown + (if def.Magazine then def.Reload / def.Magazine else 0)
	return seconds, def.Damage / seconds
end

-- quanto da pancada conta: quem troca de arma para bater com uma enquanto a outra descansa não bate mais rápido por isso. last = a pancada de antes dele, com qualquer
-- arma; a primeira vale até um segundo de briga (a arma lenta não começa ganhando)
local function share(weapon: string, last: number?, now: number): number
	local wait = (Config.Weapons :: any)[weapon].Cooldown
	return math.min(1, if last then (now - last) / (wait * Config.Combat.CooldownSlack) else 1 / wait)
end

-- part = quanto da espera a arma desta pessoa tem (Formulas.StarWait): a que bate mais vezes por segundo vale menos em cada pancada
function ArmoredRules.Strike(run: Run, id: number, weapon: string, damage: number, now: number, part: number?): (boolean, boolean)
	if (run.Phase ~= "roll" and run.Phase ~= "parked") or run.Life <= 0 or not (damage > 0) then
		return false, false
	end
	local seconds, rate = pace(weapon)
	local worth = share(weapon, if run.Hits[id] then run.Hits[id].Last else nil, now) * (part or 1)
	local mine = run.Hits[id] or { Seconds = 0, Count = 0, Last = now, Rate = rate }
	run.Hits[id] = mine
	mine.Seconds += seconds * worth
	mine.Count += 1
	mine.Last, mine.Rate = now, rate
	local people, together = 0, 0
	for _, hit in run.Hits do
		if now - hit.Last <= C.Fight.Active then
			people += 1
			together += hit.Rate
		end
	end
	local long = C.Fight.Base + (people - 1) * C.Fight.PerPlayer
	local life = run.Life - damage * worth / (together * long)
	run.Life = if run.Phase == "roll" then math.max(life, math.min(run.Life, C.Fight.RoadFloor)) else math.max(life, 0)
	if run.Life <= 0 then
		enter(run, "cash", now)
		return true, true
	end
	return true, false
end

function ArmoredRules.Stage(life: number): number
	local stage = 0
	for i, under in C.Stages do
		if life < under then
			stage = i
		end
	end
	return stage
end

function ArmoredRules.Top(run: Run): number?
	local best: number?, most, first = nil, 0, math.huge
	for id, hit in run.Hits do
		if hit.Seconds > most or (hit.Seconds == most and id < first) then
			best, most, first = id, hit.Seconds, id
		end
	end
	return best
end

---------------------------------------------------------------------
-- O prêmio
---------------------------------------------------------------------

local function shopFor(weapons: any): any
	local best: any = nil
	for _, heist in HeistBook.List() do
		if not heist.Big and HeistBook.Ready(heist, weapons) and (best == nil or heist.Money > best.Money) then
			best = heist
		end
	end
	return best
end

function ArmoredRules.Zone(weapons: any): number
	local shop = shopFor(weapons)
	return if shop then shop.Danger else 1
end

function ArmoredRules.Prize(weapons: any, top: boolean): { Values: { number }, Gold: number }
	local Z = C.Prize
	local shop = shopFor(weapons)
	local total = math.max((if shop then shop.Money else 0) * Z.Trips, Z.Least)
	local values = NoteRules.Split(total, Z.Notes)
	if top then
		table.move(NoteRules.Split(total * Z.Top, Z.TopNotes), 1, Z.TopNotes, #values + 1, values)
	end
	return { Values = values, Gold = if top then Z.TopNotes else 0 }
end

function ArmoredRules.Spots(seed: number, count: number): { NoteRules.Point }
	local R = C.Rain
	return NoteRules.Spread({
		X = R.X, Z = R.Z, Count = count, Inner = R.Inner, Outer = R.Outer, Seed = seed,
		Free = function(x: number, z: number): boolean
			local front, side = ArmoredRules.Local(PARK, x, z)
			local off = math.abs(front) < C.Size.Long / 2 + R.Off and math.abs(side) < C.Size.Wide / 2 + R.Off
			return x >= R.MinX and x <= R.MaxX and math.abs(z) <= R.MaxZ and not off
		end,
	})
end

return ArmoredRules
