--[[
	CrownRules: as contas da COROA DA AVENIDA (Config.Crown), sem Roblox (o Lune testa). Quem dá, tira e guarda é o servidor (Game/Crown); a tela
	só mostra. Uma coroa por servidor, em cima do telhado de quem está com ela.
	`base` = uma casa que concorre: { Plot, Id, Name, Income, Since?, Neighbor?, Off? }. Income = o que a máquina imprime por segundo, sem passe nem
	bônus (o que se compra na loja não compra a coroa); Off = ainda não concorre (escudo de novato ou na lição), mas quem já está com ela a mantém.
	  CrownRules.New()                        - o estado de um servidor que abriu: { Round, Rest, Plot?, Id?, Name?, From?, How?, At? }
	  CrownRules.Best(bases)                  - a que mais imprime. Empate: gente antes de vizinho, depois quem está há mais tempo, depois o terreno menor
	  CrownRules.Settle(state, bases, agora)  - o dono sumiu da lista (ou não há dono): passa para a melhor. true = mudou
	  CrownRules.Mark(state, plot, id, agora) - `id` roubou o cofre do terreno `plot`: a marca que o malote leva, ou nil (não é a base da coroa, é o
	                                            próprio dono, ou ela acabou de trocar)
	  CrownRules.Takes(state, marca, id)      - o malote com essa marca chegou na casa de `id`: a coroa é dele? A marca vale até alguém tomar a coroa;
	                                            o dono sair do jogo no meio do caminho não a apaga
	  CrownRules.Take(state, base, agora)     - tomou: a coroa vai para `base`, e descansa Config.Crown.Rest segundos
	  CrownRules.RestLeft(state, agora)       - quanto falta do descanso (s)
	  CrownRules.Gold(ultima, agora)          - as notas de ouro de quem está com ela: (quando começou a vez de agora, até quando vai)
	  CrownRules.Clean(save)                  - { Took, Seconds, Gold } do save, sem nada torto
	  CrownRules.Arc(ax, ay, az, bx, by, bz, u) - onde ela está no voo, de 0 a 1: (x, y, z)
]]

local Config = require(script.Parent.Config)

local CrownRules = {}

export type Base = { Plot: number, Id: number, Name: string, Income: number, Since: number?, Neighbor: boolean?, Off: boolean?, [string]: any }
export type State = { Round: number, Rest: number, Plot: number?, Id: number?, Name: string?, From: number?, How: string?, At: number? }
export type Save = { Took: number, Seconds: number, Gold: number }

local C = Config.Crown

-- um número de verdade; o resto (nil, texto, NaN, infinito) vira `other`
local function number(value: any, other: number): number
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then value else other
end

function CrownRules.New(): State
	return { Round = 0, Rest = 0 }
end

-- a é melhor que b?
local function better(a: Base, b: Base): boolean
	local x, y = number(a.Income, 0), number(b.Income, 0)
	if x ~= y then
		return x > y
	end
	if (a.Neighbor == true) ~= (b.Neighbor == true) then
		return b.Neighbor == true
	end
	local since, other = number(a.Since, math.huge), number(b.Since, math.huge)
	if since ~= other then
		return since < other
	end
	return a.Plot < b.Plot
end

function CrownRules.Best(bases: { Base }): Base?
	local best: Base? = nil
	for _, base in bases do
		if not base.Off and (not best or better(base, best)) then
			best = base
		end
	end
	return best
end

-- a coroa muda de telhado: From guarda o de antes (é de lá que ela sai voando)
local function move(state: State, base: Base?, how: string?, now: number)
	state.From = state.Plot
	state.Plot = if base then base.Plot else nil
	state.Id = if base then base.Id else nil
	state.Name = if base then base.Name else nil
	state.How = if base then how else nil
	state.At = now
end

function CrownRules.Settle(state: State, bases: { Base }, now: number): boolean
	if state.Id then
		for _, base in bases do
			if base.Id == state.Id then
				if base.Plot == state.Plot then
					return false
				end
				move(state, base, state.How, now) -- a mesma pessoa, em outro terreno
				return true
			end
		end
	end
	local best = CrownRules.Best(bases)
	if not best and not state.Id then
		return false
	end
	move(state, best, "best", now)
	state.Rest = now + C.Rest
	return true
end

function CrownRules.RestLeft(state: State, now: number): number
	return math.max(0, state.Rest - now)
end

function CrownRules.Mark(state: State, plot: number, id: number, now: number): number?
	if state.Plot == nil or state.Plot ~= plot or state.Id == id or CrownRules.RestLeft(state, now) > 0 then
		return nil
	end
	return state.Round
end

function CrownRules.Takes(state: State, mark: any, id: number): boolean
	return type(mark) == "number" and mark == state.Round and state.Id ~= id
end

function CrownRules.Take(state: State, base: Base, now: number)
	move(state, base, "took", now)
	state.Rest = now + C.Rest
	state.Round += 1 -- as outras marcas que estavam na rua não valem mais
end

function CrownRules.Gold(last: number, now: number): (number, number)
	local start = number(last, 0)
	if start > now or now - start >= C.GoldEvery then
		start = now
	end
	return start, start + C.Gold
end

function CrownRules.Clean(raw: any): Save
	local save = if type(raw) == "table" then raw else {}
	return {
		Took = math.floor(math.max(0, number(save.Took, 0))),
		Seconds = math.max(0, number(save.Seconds, 0)),
		Gold = math.max(0, number(save.Gold, 0)),
	}
end

function CrownRules.Arc(ax: number, ay: number, az: number, bx: number, by: number, bz: number, u: number): (number, number, number)
	u = math.clamp(u, 0, 1)
	if u == 1 then
		return bx, by, bz
	end
	local s = u * u * (3 - 2 * u) -- sai e chega devagar
	local far = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	local height = C.Arc[1] + C.Arc[2] * far
	return ax + (bx - ax) * s, ay + (by - ay) * s + 4 * height * u * (1 - u), az + (bz - az) * s
end

return CrownRules
