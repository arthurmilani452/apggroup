--[[
	LevelRules (ModuleScript em ReplicatedStorage > Shared): as contas dos 30 níveis da base, sem Roblox (o Lune testa). Os números: Shared/LevelBook e Config.Farm.
	O nível é o Farm do save (1 a 30). House, Fence e Treadmill.Tier continuam no save e são sempre pelo menos o que o nível dá (Raise): o resto do jogo lê os campos
	de sempre.
	  LevelRules.Level(save)                   -> o nível da base, de 1 ao último
	  LevelRules.Ore(nível)                    -> o minério dele, o índice (1 a 8) e o passo dentro dele (1 = acabou de chegar)
	  LevelRules.Steps(índice)                 -> quantos níveis tem esse minério
	  LevelRules.Next(nível)                   -> o próximo nível e o preço, ou nil: o último que está aberto
	  LevelRules.Gives(nível)                  -> { House, Fence, Tier }: o que o nível dá
	  LevelRules.Raise(save)                   -> põe no save o que o nível dá, sem nunca baixar nada. Devolve o save
	  LevelRules.Migrate(save)                 -> uma vez na vida (save.Levels): o que a pessoa já gastou em casa, cercado, máquina e esteira vira o nível
	  LevelRules.Scale(nível)                  -> quantas vezes a máquina rende mais que a do nível 10 (1 até ele): o que é medido nela (os tesouros) acompanha
	  LevelRules.Loot(nível)                   -> quantas vezes mais vale o que se rouba
	  LevelRules.Price(preço, nível)           -> quanto custa, para quem está nesse nível, o que tem preço de loja (pistão, decodificador, fumaça, skate, fôlego,
	                                              guardas, túnel): os mesmos minutos da máquina de quem está no 10. Até ele é o preço da tabela; daí em diante sobe com o
	                                              Scale, em dois algarismos ($27 mil, e não $26.538). Quem cobra e quem mostra perguntam aqui
	  LevelRules.Stolen(quanto, dono, ladrão, rende?)  -> o dinheiro do cofre do outro na escala de quem leva: os mesmos minutos, da máquina dele. rende = o
	                                              que a base do dono dá por segundo com os tesouros e os passes: sem isso, um amigo de nível baixo cheio deles fabricava dinheiro
	  LevelRules.Income(renda)                 -> o Loot de quem tem essa renda da máquina (para quem só conhece a renda): os pisos e tetos em preço de loja crescem com ela
	  LevelRules.Bag(malote, nível)            -> quanto o malote (o registro do Game/Carry) vale para quem está nesse nível, sem os bônus. O do tesouro de
	                                              um andar (Rate) sobe com o nível como o de loja, até o teto dele
	  LevelRules.Slip(malote)                  -> o que a tela precisa saber de um malote que já não está nas costas (a cadeia, a foto da delegacia) para o Bag dar o mesmo valor
	  LevelRules.Floors(nível)                 -> os andares do prédio, de baixo para cima: { { Ore, Y, Step, More, Top } }. Step = quantos passos dele já apareceram; More =
	                                              quantos pavimentos simples ele tem em cima (Andar<n>, um por nível depois do primeiro); Top = é o último (leva o telhado)
	  LevelRules.Keeps(peça, passo, topo)      -> a peça do modelo (o nome dela) já aparece? P2_ a P4_ = a partir desse passo do minério; Topo_ e Topo2_ a Topo4_ = só no andar de cima
	  LevelRules.Kmh(kmh, nível) / Legs(nível) -> o número da velocidade na tela, e as pernas a mais de verdade (studs/s)
]]

local Book = require(script.Parent.LevelBook)
local Config = require(script.Parent.Config)

local LevelRules = {}

export type Ore = { Id: string, From: number, House: number, Gate: number, High: number, Tone: { { number } } }
export type Floor = { Ore: Ore, Index: number, Y: number, Step: number, More: number, Top: boolean }

local ORES = Book.Ores :: { Ore }
local INCOME, COSTS = Config.Farm.Income, Config.Farm.Costs
local LAST = #INCOME
local BASE = 10 -- daqui para baixo tudo é o de sempre

-- o que cada coisa custava quando se comprava uma por uma (até a versão 426): só para a mudança do save
local OLD = {
	House = { 0, 2000, 60000, 2000000 },
	Fence = { 1000, 40000, 1200000 },
	Farm = { 0, 100, 500, 2500, 12000, 50000, 250000, 950000, 2860000, 8600000 },
	Tier = { 0, 25000, 250000, 2500000, 25000000 },
}

local function whole(v: any, low: number, high: number): number
	local n = tonumber(v)
	if n == nil or n ~= n then
		return low
	end
	return math.clamp(math.floor(n), low, high)
end

function LevelRules.Level(save: any): number
	return whole(type(save) == "table" and save.Farm, 1, LAST)
end

function LevelRules.Ore(level: number): (Ore, number, number)
	local n = whole(level, 1, LAST)
	local index = 1
	for i, ore in ORES do
		if n >= ore.From then
			index = i
		end
	end
	return ORES[index], index, n - ORES[index].From + 1
end

function LevelRules.Steps(index: number): number
	local nxt = ORES[index + 1]
	return (if nxt then nxt.From else LAST + 1) - ORES[index].From
end

function LevelRules.Next(level: number): (number?, number?)
	local up = whole(level, 1, LAST) + 1
	if up > math.min(Book.Open, LAST) then
		return nil, nil
	end
	return up, COSTS[up]
end

function LevelRules.Gives(level: number): { House: number, Fence: number, Tier: number }
	local ore, index = LevelRules.Ore(level)
	local tier = 1
	for i, from in Book.Belts do
		if level >= from then
			tier = i
		end
	end
	return { House = ore.House, Fence = index, Tier = tier }
end

function LevelRules.Raise(save: any): any
	local gives = LevelRules.Gives(LevelRules.Level(save))
	save.House = math.max(whole(save.House, 1, #OLD.House), gives.House)
	save.Fence = gives.Fence -- o muro é sempre o do minério: o de antes virou nível no Migrate
	if type(save.Treadmill) ~= "table" then
		save.Treadmill = { Tier = 1, Level = 0, Bar = 0 }
	end
	save.Treadmill.Tier = math.max(whole(save.Treadmill.Tier, 1, #OLD.Tier), gives.Tier)
	return save
end

local function spent(list: { number }, upTo: number): number
	local sum = 0
	for i = 1, math.min(upTo, #list) do
		sum += list[i]
	end
	return sum
end

function LevelRules.Migrate(save: any): boolean
	if whole(save.Levels, 0, 1) == 1 then
		return false
	end
	local tier = if type(save.Treadmill) == "table" then save.Treadmill.Tier else 1
	local paid = spent(OLD.House, whole(save.House, 1, #OLD.House)) + spent(OLD.Fence, whole(save.Fence, 0, #OLD.Fence)) + spent(OLD.Farm, whole(save.Farm, 1, #OLD.Farm))
		+ spent(OLD.Tier, whole(tier, 1, #OLD.Tier))
	local level, sum = LevelRules.Level(save), 0
	for n = 1, math.min(Book.Open, LAST) do
		sum += COSTS[n]
		if sum <= paid then
			level = math.max(level, n)
		end
	end
	save.Farm, save.Levels = level, 1
	LevelRules.Raise(save)
	return true
end

function LevelRules.Scale(level: number): number
	return math.max(1, INCOME[whole(level, 1, LAST)] / INCOME[BASE])
end

function LevelRules.Loot(level: number): number
	return math.max(1, INCOME[whole(level, 1, LAST)] * 3600 / Book.RobHour)
end

function LevelRules.Price(price: number, level: number): number
	local times = LevelRules.Scale(level)
	if times == 1 or price <= 0 then
		return price
	end
	local money = price * times
	local unit = 10 ^ (math.floor(math.log10(money)) - 1)
	return math.floor(money / unit + 0.5) * unit
end

function LevelRules.Income(income: number): number
	return if type(income) == "number" and income == income then math.max(1, income * 3600 / Book.RobHour) else 1
end

function LevelRules.Bag(m: any, level: number): number
	if m.Kind == "treasure" then
		return m.Amount
	elseif m.Rate then -- o tesouro de um andar (Shared/FloorRules.Bag): preço de rua, com o teto em segundos da máquina de quem leva
		return math.floor(m.Amount * math.min(LevelRules.Loot(level), m.Rate * INCOME[whole(level, 1, LAST)]) + 0.5)
	elseif m.Kind == "invasion" and not m.Neighbor then
		local owner = tonumber(m.Level) or level -- o nível de quem foi roubado
		return if owner == level then m.Amount else LevelRules.Stolen(m.Amount, owner, level, m.Flow)
	end
	local times = LevelRules.Loot(level)
	return if times == 1 then m.Amount else math.floor(m.Amount * times + 0.5)
end

function LevelRules.Slip(m: any): any
	return { Kind = m.Kind, ShopId = m.ShopId, Item = m.Item, Amount = m.Amount, Neighbor = m.Neighbor, Rate = m.Rate, Level = m.Level, Flow = m.Flow }
end

function LevelRules.Stolen(amount: number, owner: number, thief: number, flow: number?): number
	local second = math.max(INCOME[whole(owner, 1, LAST)], if type(flow) == "number" and flow == flow then flow else 0)
	local worth = math.floor(amount * INCOME[whole(thief, 1, LAST)] / second + 0.5)
	return if amount > 0 then math.max(1, worth) else worth
end

-- a altura de tudo o que um minério pôs no prédio: o andar dele (o da Pedra vale por dois) e os pavimentos de cada nível depois
function LevelRules.Tall(floor: Floor): number
	local T = Book.Tower
	return if floor.Index == 1 then T.Floor * (floor.Step - 1) else T.Floor * (if floor.Index == 2 then T.Low else 1) + floor.More * T.Extra
end

function LevelRules.Floors(level: number): { Floor }
	local _, now, step = LevelRules.Ore(level)
	local out: { Floor } = {}
	if now == 1 then -- a madeira: o puxadinho entra no nível 2 e o andar de cima no 3
		if step >= 2 then
			table.insert(out, { Ore = ORES[1], Index = 1, Y = 0, Step = step, More = 0, Top = true })
		end
		return out
	end
	local y = 0
	for i = 2, now do
		local at = if i == now then step else LevelRules.Steps(i)
		table.insert(out, { Ore = ORES[i], Index = i, Y = y, Step = at, More = at - 1, Top = i == now })
		y += LevelRules.Tall(out[#out])
	end
	return out
end

-- da Pedra em diante a base é o prédio, no lugar da casa; antes, o barraco com o puxadinho
function LevelRules.IsTower(level: number): boolean
	local _, now = LevelRules.Ore(level)
	return now >= 2
end

-- o alto do prédio, com o enfeite do telhado (0 = ainda não há prédio)
function LevelRules.Roof(level: number): number
	local list = if LevelRules.IsTower(level) then LevelRules.Floors(level) else {}
	local last = list[#list]
	return if last then last.Y + last.Ore.Top + last.More * Book.Tower.Extra else 0
end

-- o que ocupa o chão no lugar da casa, no frame da porta: { x0, x1, y1, z0, z1 }. A portaria e o corpo do prédio, ou o barraco
function LevelRules.Masses(level: number, door: number): { { number } }
	if not LevelRules.IsTower(level) then
		local look = Config.PlotLook.House[LevelRules.Gives(level).House]
		return { { -look.W / 2, look.W / 2, look.H + look.Rise, -look.D, 0 } }
	end
	local T, P, list = Book.Tower, Book.Porch, LevelRules.Floors(level)
	local last = list[#list]
	local tall = last.Y + LevelRules.Tall(last)
	return { { -P.W / 2, P.W / 2, P.H, P.Back, P.Front }, { -T.W / 2, T.W / 2, tall, T.Z - T.D / 2 - door, T.Z + T.D / 2 - door } }
end

-- o andar tem o anexo de trás? (a peça "P2_" da Pedra e "P3_" dos outros, no modelo)
function LevelRules.HasAnnex(floor: Floor): boolean
	return floor.Index >= 2 and floor.Step >= (if floor.Index == 2 then 2 else 3)
end

-- alguma coisa passa pelo meio do muro de trás? (o puxadinho do barraco ou o anexo do térreo)
function LevelRules.CrossesBack(level: number): boolean
	local first = LevelRules.Floors(level)[1]
	return first ~= nil and (first.Index == 1 or LevelRules.HasAnnex(first))
end

local function holds(m: { number }, x: number, y: number, z: number): boolean
	return x > m[1] + 0.2 and x < m[2] - 0.2 and y > 0 and y < m[3] and z > m[4] + 0.2 and z < m[5] - 0.2
end

-- dentro do que ocupa o chão no lugar da casa? (x, y, z no frame da porta; encostado pelo lado de fora não conta)
function LevelRules.Within(level: number, door: number, x: number, y: number, z: number): boolean
	for _, m in LevelRules.Masses(level, door) do
		if holds(m, x, y, z) then
			return true
		end
	end
	return false
end

-- o que cresce atrás dela, no mesmo frame e do mesmo jeito das Masses: o puxadinho da Madeira ou o anexo do prédio (as caixas Body e Annex do Game/PlotBuilder)
function LevelRules.Backs(level: number, door: number): { { number } }
	local T, first = Book.Tower, LevelRules.Floors(level)[1]
	if not first or not LevelRules.CrossesBack(level) then
		return {}
	elseif first.Index == 1 then
		return { { -T.Lean.W / 2, T.Lean.W / 2, LevelRules.Tall(first), T.Lean.Z - T.D / 2 - door, T.Lean.Z + T.Lean.Front - door } }
	end
	local back = T.Z - T.D / 2 - door
	return { { -T.Wing / 2, T.Wing / 2, LevelRules.Tall(first) - first.More * T.Extra - 1, back - T.Back, back } }
end

function LevelRules.Behind(level: number, door: number, x: number, y: number, z: number): boolean
	local back = LevelRules.Backs(level, door)[1]
	return back ~= nil and holds(back, x, y, z)
end

function LevelRules.Keeps(name: string, step: number, top: boolean): boolean
	local roof = string.match(name, "^Topo(%d?)_")
	local need = roof or string.match(name, "^P(%d)_")
	return (roof == nil or top) and (tonumber(need) or 1) <= step
end

function LevelRules.Kmh(kmh: number, level: number): number
	return kmh * Book.SpeedTimes ^ math.max(0, whole(level, 1, LAST) - BASE)
end

function LevelRules.Legs(level: number): number
	return Book.SpeedLegs * math.max(0, whole(level, 1, LAST) - BASE)
end

return LevelRules
