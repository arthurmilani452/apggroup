--[[
	CrownRules: as contas da COROA DA AVENIDA (Config.Crown), sem Roblox (o Lune testa). Quem dá, tira e guarda é o servidor (Game/Crown); a tela
	só mostra. Uma coroa por servidor, em cima do telhado de quem está com ela.
	`base` = uma casa que concorre: { Plot, Id, Name, Income, Since?, Neighbor?, Off? }. Income = o que a máquina imprime por segundo, sem passe nem
	bônus (o que se compra na loja não compra a coroa); Off = ainda não concorre (escudo de novato ou na lição), mas quem já está com ela a mantém.
	  CrownRules.New()                        - o estado de um servidor que abriu: { Round, Rest, Plot?, Id?, Name?, From?, How?, At? }
	  CrownRules.Best(bases)                  - a que mais imprime. Empate: gente antes de vizinho, depois quem está há mais tempo, depois o terreno menor
	  CrownRules.Settle(state, bases, agora)  - o dono sumiu da lista (ou não há dono): passa para a melhor, e descansa (na casa de um vizinho, não). true = mudou
	  CrownRules.Mark(state, plot, id, agora) - `id` roubou o cofre do terreno `plot`: a marca que o malote leva, ou nil (não é a base da coroa, é o
	                                            próprio dono, ou ela acabou de trocar)
	  CrownRules.Takes(state, marca, id)      - o malote com essa marca chegou na casa de `id`: a coroa é dele? A marca vale até alguém tomar a coroa;
	                                            o dono sair do jogo no meio do caminho não a apaga
	  CrownRules.Take(state, base, agora)     - tomou: a coroa vai para `base`, e descansa Config.Crown.Rest segundos
	  CrownRules.RestLeft(state, agora)       - quanto falta do descanso (s)
	  CrownRules.Told(state, antes, id)       - ela mudou: o que `id` lê (a chave do texto), ou nil. antes = { Id?, Here? }, quem estava com ela e se estava
	                                            jogando. Quem a tomou vê a cena; quem já era o dono e só mudou de terreno não lê nada; quem entrou no jogo
	                                            e é dono da casa onde ela já estava ganhou agora
	  CrownRules.Gold(ultima, agora)          - as notas de ouro de quem está com ela: (quando começou a vez de agora, até quando vai)
	  CrownRules.Clean(save)                  - { Took, Seconds, Gold } do save, sem nada torto
	  CrownRules.Arc(ax, ay, az, bx, by, bz, u) - onde ela está no voo, de 0 a 1: (x, y, z)
	  CrownRules.Fly(t)                       - o voo aos t segundos: (quanto do arco já andou, 0 a 1; quanto está achatada, 1 = normal; quanto já girou,
	                                            0 a 1). Ela se agacha, salta esticada, bate no telhado novo, achata e assenta
	  CrownRules.Chase(de, ate, frente, t)    - a câmera de quem ganhou, atrás dela: (x, y, z, olha x, y, z, lente). de e ate = { x, y, z } do pé dela nos
	                                            dois telhados; frente = { x, z }, de que lado a casa nova olha. Acaba parada na frente da casa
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
	-- o descanso protege gente. O vizinho está fora do jogo e não perde nada, e a casa dele só abre uma vez por dia para cada um: lá ela sai na hora
	state.Rest = if best and best.Neighbor then now else now + C.Rest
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

function CrownRules.Told(state: State, before: { Id: number?, Here: boolean?, [string]: any }, id: number): string?
	if not state.Id then
		return nil
	end
	local took = state.How == "took" and before.Id ~= state.Id -- alguém a trouxe agora, na entrega
	if id == state.Id then
		return if took or before.Id == id and before.Here then nil else "CROWN_GOT"
	end
	return if not took then nil elseif id == before.Id then "CROWN_LOST" else "CROWN_TOOK"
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

-- de 0 a 1, saindo e chegando devagar
local function ease(k: number): number
	k = math.clamp(k, 0, 1)
	return k * k * (3 - 2 * k)
end

function CrownRules.Fly(t: number): (number, number, number)
	local L = Config.CrownLook
	local go, stop, squash = L.Crouch, C.Fly - L.Settle, L.Squash
	if t <= 0 then
		return 0, 1, 0
	elseif t < go then -- agacha até 2/3 do tempo e solta a mola
		local k = t / go * 1.5
		return 0, if k < 1 then 1 - squash * math.sin(k * math.pi / 2) else 1 - squash + 1.5 * squash * ease((k - 1) * 2), 0
	elseif t < stop then
		local u = (t - go) / (stop - go)
		return u, 1 + 0.5 * squash * math.max(0, 1 - u * 3), ease(u)
	end
	local k = math.clamp((t - stop) / L.Settle, 0, 1)
	if k < 0.16 then -- bateu no telhado
		return 1, 1 - squash * math.sin(k / 0.16 * math.pi / 2), 1
	end
	local q = (k - 0.16) / 0.84
	return 1, 1 - squash * math.cos(q * math.pi * 2.5) * (1 - q) ^ 2, 1
end

-- o tamanho dela em cima de um prédio de `roof` studs: cresce com ele, para se ver da avenida (Config.Crown.Tower)
function CrownRules.Size(base: number, roof: number): number
	local T = Config.Crown.Tower
	return base * math.clamp(1 + (roof - T.From) * T.Grow, 1, T.Most)
end

-- size = o tamanho dela na casa nova, em vezes o de um prédio baixo: a grande pede a câmera mais longe
function CrownRules.Chase(from: { number }, to: { number }, front: { number }, t: number, size: number?): (number, number, number, number, number, number, number)
	local L = Config.CrownLook
	local u = CrownRules.Fly(t)
	local x, y, z = CrownRules.Arc(from[1], from[2], from[3], to[1], to[2], to[3], u)
	local dx, dz = to[1] - from[1], to[3] - from[3]
	local far = math.sqrt(dx * dx + dz * dz)
	if far < 1 then
		dx, dz, far = -front[1], -front[2], 1
	end
	dx, dz = dx / far, dz / far
	local s, mid = ease(u), math.sin(math.pi * u)
	-- começa atrás dela, na direção do voo, e acaba na frente da casa nova, um pouco de lado; no meio ela foge da câmera, que corre atrás
	local back = L.Chase[1] + 10 * mid
	local big = math.max(1, size or 1)
	local side, up, ahead = L.End[1] * big, L.End[2] * big, L.End[3] * big
	local ex, ez = front[1] * ahead + front[2] * side, front[2] * ahead - front[1] * side
	local ox, oy, oz = -dx * back * (1 - s) + ex * s, L.Chase[2] + (up - L.Chase[2]) * s, -dz * back * (1 - s) + ez * s
	-- as duas pontas podem ser quase opostas: a câmera dá a volta por fora dela, sem passar por dentro
	local flat, least = math.sqrt(ox * ox + oz * oz), L.Chase[1] + (ahead - L.Chase[1]) * s
	if flat < least then
		if flat < 1e-3 then
			ox, oz, flat = ez, -ex, math.sqrt(ex * ex + ez * ez)
		end
		ox, oz = ox / flat * least, oz / flat * least
	end
	local lens = L.Lens[1] + (L.Lens[3] - L.Lens[1]) * s + (L.Lens[2] - (L.Lens[1] + L.Lens[3]) / 2) * mid
	local middle = 4 * (1 + (big - 1) * s)
	return x + ox, y + middle + oy, z + oz, x, y + middle - L.Look * s, z, lens
end

return CrownRules
