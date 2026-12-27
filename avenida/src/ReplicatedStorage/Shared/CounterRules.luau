--!strict
--[[
	CounterRules (ModuleScript em ReplicatedStorage.Shared): o que o atendente de um balcão faz agora. Lógica pura (sem Roblox), testada no Lune; quem mostra é o
	StarterPlayerScripts/Clerks, e os números são do Config.Counter.
	  CounterRules.New(now) -> atendente
	  CounterRules.Step(clerk, now, see, C, long, random) -> o clipe que começa agora, ou nil (continua o que estava)
	      see = { Danger = estão roubando a loja ou o alarme toca, By = quem está roubando, Who = quem está perto do balcão, Film = uma cena nesta tela }
	      long(kind) = quanto dura o clipe; random() = de 0 a 1
	Os estados: Idle (a mania dele) -> Greet (alguém chegou) -> Idle; o assalto começa: Scare -> Hide <-> Peek -> Rise -> Idle. Quem acabou de roubar e continua
	por perto o deixa escondido (Grudge). Durante uma cena ele não cumprimenta, não espia e não levanta: ninguém novo na foto.
	  CounterRules.Spot(counter, door, spot) -> x, y, z, ox, oz     onde ele fica e para onde olha: counter = { x, y, z, largura, altura, fundura } do Counter (em
	      pé, alinhado com o mapa), door = { x, z } da porta da rua, spot = { U = para a direita de quem sai, Back = atrás do balcão, Up = quanto sobe }
]]

local CounterRules = {}

export type Clerk = { Do: string, Since: number, Calm: number, Peek: number, Met: { [any]: number }, Bad: { [any]: number } }
export type See = { Danger: boolean, By: any?, Who: any?, Film: boolean }

function CounterRules.New(now: number): Clerk
	return { Do = "Idle", Since = now, Calm = -math.huge, Peek = 0, Met = {}, Bad = {} }
end

function CounterRules.Step(c: Clerk, now: number, see: See, C: any, long: (string) -> number, random: () -> number): string?
	if see.By ~= nil then
		c.Bad[see.By] = now
	end
	local who = see.Who
	local danger = see.Danger or (who ~= nil and now - (c.Bad[who] or -math.huge) < C.Grudge)
	if danger then
		c.Calm = now
	end
	local age = now - c.Since
	local function go(what: string): string
		c.Do, c.Since = what, now
		if what == "Hide" then
			c.Peek = now + C.Peek[1] + (C.Peek[2] - C.Peek[1]) * random()
		end
		return what
	end
	if c.Do == "Scare" then
		return if age >= long("Scare") then go("Hide") else nil
	elseif c.Do == "Peek" then
		return if age >= long("Peek") or see.Film then go("Hide") else nil
	elseif c.Do == "Hide" then
		if see.Film then
			return nil
		elseif now - c.Calm >= C.Calm then
			return go("Rise")
		end
		return if now >= c.Peek then go("Peek") else nil
	end
	-- em pé
	if danger then
		return go("Scare")
	elseif c.Do ~= "Idle" then
		return if age >= long(c.Do) then go("Idle") else nil
	elseif who ~= nil then
		local met = c.Met[who]
		c.Met[who] = now -- enquanto a pessoa fica ali, o tempo não conta
		if (met == nil or now - met > C.Again) and not see.Film then
			return go("Greet")
		end
	end
	return nil
end

function CounterRules.Spot(counter: { number }, door: { number }, spot: any): (number, number, number, number, number)
	local dx, dz = door[1] - counter[1], door[2] - counter[3]
	local alongX = math.abs(dx) > math.abs(dz)
	local ox, oz = if alongX then math.sign(dx) else 0, if alongX then 0 else math.sign(dz)
	local back = (if alongX then counter[4] else counter[6]) / 2 + spot.Back
	-- a direita de quem anda para a rua: (ox, oz) girado
	local rx, rz = -oz, ox
	return counter[1] + rx * spot.U - ox * back, counter[2] - counter[5] / 2 + spot.Up, counter[3] + rz * spot.U - oz * back, ox, oz
end

return CounterRules
