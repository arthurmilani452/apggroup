--[[
	TapRules: as contas do GATO DA MÁQUINA (Config.Tap), sem Roblox (o Lune testa). "Fazer um gato" é puxar luz do vizinho: o gatinho mecânico
	mascarado morde a máquina de quem foi invadido e manda uma parte do que ela imprime para o cofre de quem o pôs. Quem decide é o servidor
	(Game/Tap); a tela só mostra o fio.
	  TapRules.Rate(vitima, ladrao)   - quanto ele puxa por segundo: Share da máquina da vítima, sem passar de Cap da máquina do próprio ladrão
	  TapRules.Wind(trazido)          - quantos segundos de corda ele precisa depois de voltar. trazido = o que trouxe, contado em segundos da máquina do ladrão
	  TapRules.Clean(save, agora)     - { Put, Brought, Ready } do save, sem nada torto (Ready = desde quando dá para pôr outro)
	  TapRules.Encode(lista) / Decode(texto) - os gatos ligados, no atributo Taps de ReplicatedStorage.Dispute: { Plot = a vítima, From = o ladrão, At, Until }
	  TapRules.Route(vitima, ladrao, nivel, faixa) - o caminho do fio: { Points, Length }. vitima e ladrao = { X, Z, Fx, Fz } (o terreno no mundo e para
	                                    onde ele olha); nivel = o da casa da vítima (a caixinha muda de altura); faixa = o número do terreno dela. Cada ponto:
	                                    X, Z, e Y = a altura na parede, ou Floor = true: no chão, e quem acha a altura do piso é a tela
	  TapRules.Along(caminho, s)      - o ponto a `s` studs do começo: x, y, z, está no chão?, e para onde ele anda (dx, dz)
	  TapRules.Pieces(pontos, folga, maior) - os pedaços retos que desenham o fio: { { do ponto, ao ponto } }. pontos = { { x, y, z } } já com a altura do
	                                    chão; nenhum ponto fica a mais de `folga` do pedaço dele, e nenhum pedaço passa de `maior` studs
]]

local Config = require(script.Parent.Config)

local TapRules = {}

export type Tap = { Plot: number, From: number, At: number, Until: number, [string]: any }
export type Save = { Put: number, Brought: number, Ready: number }

local C = Config.Tap
local FULL = C.Cap * C.Last -- um gato inteiro, no teto (em segundos da máquina do ladrão)

-- um número de verdade; o resto (nil, texto, NaN, infinito) vira `other`
local function number(value: any, other: number): number
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then value else other
end

function TapRules.Rate(victim: number, thief: number): number
	return math.max(0, math.min(number(victim, 0) * C.Share, number(thief, 0) * C.Cap))
end

function TapRules.Wind(brought: number): number
	return math.floor(math.clamp(number(brought, 0) * C.Wind, C.MinWind, FULL * C.Wind) + 0.5)
end

function TapRules.Clean(raw: any, now: number): Save
	local save = if type(raw) == "table" then raw else {}
	return {
		Put = math.floor(math.max(0, number(save.Put, 0))),
		Brought = math.max(0, number(save.Brought, 0)),
		Ready = math.clamp(number(save.Ready, 0), 0, now + C.Last + TapRules.Wind(FULL)),
	}
end

function TapRules.Encode(taps: { Tap }): string
	local list = table.clone(taps)
	table.sort(list, function(a, b)
		return a.Plot < b.Plot
	end)
	local out = {}
	for _, tap in list do
		table.insert(out, string.format("%d:%d:%.2f:%.2f", tap.Plot, tap.From, tap.At, tap.Until))
	end
	return table.concat(out, ";")
end

function TapRules.Decode(text: any): { Tap }
	local out: { Tap } = {}
	if type(text) ~= "string" then
		return out
	end
	for _, piece in string.split(text, ";") do
		local plot, from, at, untilAt = string.match(piece, "^(%d+):(%d+):([%d%.]+):([%d%.]+)$")
		local tap = { Plot = tonumber(plot), From = tonumber(from), At = tonumber(at), Until = tonumber(untilAt) }
		if tap.Plot and tap.From and tap.At and tap.Until and tap.Plot ~= tap.From then
			table.insert(out, tap :: any)
		end
	end
	return out
end

---------------------------------------------------------------------
-- O caminho do fio
---------------------------------------------------------------------

export type Plot = { X: number, Z: number, Fx: number, Fz: number }
export type Spot = { X: number, Y: number, Z: number, Floor: boolean }
export type Route = { Points: { Spot }, Length: number }

type Node = { number } -- x, altura, z; o quarto número = o raio da curva ali (nil = ponto de linha reta; 0 = a curva vai de um vizinho ao outro)

local W = C.Wire
local FACADE = -2 -- a parede da frente fica a tanto do meio do terreno (o ponto Door do PlotBuilder)
local FLAT = 0.1 + W.Radius -- a altura do fio deitado na grama do quintal: a curva da parede termina aí, e não dentro do chão

local function far(a: Node, b: Node): number
	return math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2 + (a[3] - b[3]) ^ 2)
end

local function between(a: Node, b: Node, k: number): Node
	return { a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k }
end

-- cada quina marcada vira uma curva
local function round(nodes: { Node }): { Node }
	local out: { Node } = {}
	for i, at in nodes do
		local before, after = nodes[i - 1], nodes[i + 1]
		local bend = at[4]
		if bend and before and after then
			local a, b = far(before, at), far(at, after)
			local whole = bend == 0
			-- duas curvas seguidas dividem o pedaço reto do meio; sem outra do lado, a curva pode usar quase todo ele
			local start = between(at, before, if whole then 1 else math.min(bend, if before[4] then a / 2 else a * 0.9) / a)
			local stop = between(at, after, if whole then 1 else math.min(bend, if after[4] then b / 2 else b * 0.9) / b)
			for k = if whole then 0.125 else 0, if whole then 0.876 else 1, 0.125 do
				table.insert(out, between(between(start, at, k), between(at, stop, k), k))
			end
		else
			table.insert(out, at)
		end
	end
	return out
end

-- um ponto a cada Step, e o último
local function even(nodes: { Node }): Route
	local points: { Spot }, length, want = {}, 0, 0
	local function add(at: Node)
		local floor = at[2] < FLAT + 0.01
		table.insert(points, { X = at[1], Y = if floor then 0 else at[2], Z = at[3], Floor = floor })
	end
	for i = 1, #nodes - 1 do
		local a, b = nodes[i], nodes[i + 1]
		local d = far(a, b)
		while want <= length + d and d > 0 do
			add(between(a, b, (want - length) / d))
			want += W.Step
		end
		length += d
	end
	if length - (want - W.Step) > 1e-3 then
		add(nodes[#nodes])
	end
	return { Points = points, Length = length }
end

function TapRules.Route(from: Plot, to: Plot, level: number, lane: number): Route
	local nodes: { Node } = {}
	local function put(base: Plot, x: number, y: number, z: number, bend: number?)
		table.insert(nodes, { base.X + base.Fz * x + base.Fx * z, y, base.Z - base.Fx * x + base.Fz * z, bend } :: any)
	end
	-- a volta da praça é um círculo em torno do meio do mundo; o +x do terreno anda no sentido em que o ângulo cresce
	local ring = W.Ring + (lane - 4) * W.Lane
	local function around(angle: number, bend: number?)
		local r = ring - W.Dip[2] * math.exp(-((angle - W.Dip[1]) / W.Dip[3]) ^ 2)
		table.insert(nodes, { r * math.cos(math.rad(angle)), 0, r * math.sin(math.rad(angle)), bend } :: any)
	end
	local far0, far1 = math.sqrt(from.X ^ 2 + from.Z ^ 2) - ring - W.Bend, math.sqrt(to.X ^ 2 + to.Z ^ 2) - ring - W.Bend -- onde a curva da praça começa
	local function sway(z: number): number
		return W.Sway[1] * math.sin(z * W.Sway[2] + lane)
	end

	-- a parede da vítima: sai do lado da caixinha, contorna as travas e desce
	local box = C.Box[math.clamp(level, 1, #C.Box)]
	local x, wall = box[1] - C.BoxSize[1] / 2 + 0.2, FACADE + 0.35
	put(from, math.max(x, W.Drop[1] + 0.05), box[2] - 0.5, wall)
	put(from, W.Drop[1], box[2] - 0.5, wall, 1.3)
	put(from, W.Drop[1], FLAT, wall, 1.3)
	-- o quintal e o caminho dela, até a praça
	put(from, W.Drop[1], 0, W.Drop[2], W.Bend)
	put(from, -W.Side, 0, W.Join, W.Bend)
	for z = W.Join + 6, far0 - 4, 5 do
		put(from, -W.Side + sway(z), 0, z)
	end
	put(from, -W.Side, 0, far0)
	-- a volta
	local lean, turn = math.deg(math.asin(W.Side / ring)), math.deg(W.Bend / ring)
	local a, b = math.deg(math.atan2(from.Z, from.X)) % 360 - lean, math.deg(math.atan2(to.Z, to.X)) % 360 + lean
	local way = if b > a then 1 else -1
	around(a, 0)
	for angle = a + turn * way, b - (turn + 1) * way, 3 * way do
		around(angle)
	end
	around(b - turn * way)
	around(b, 0)
	-- o caminho e o quintal do ladrão, e a parede dele
	put(to, W.Side, 0, far1)
	for z = far1 - 4, W.Join + 6, -5 do
		put(to, W.Side + sway(z), 0, z)
	end
	put(to, W.Side, 0, W.Join, W.Bend)
	put(to, W.In[1], 0, W.Drop[2], W.Bend)
	put(to, W.In[1], FLAT, FACADE + 1.6, 1.2) -- sobe de mansinho até a boca da patinha
	put(to, W.In[1], W.In[2], FACADE + 0.7, 0.6)
	put(to, W.In[1], W.In[2], FACADE - 0.5)
	return even(round(nodes))
end

function TapRules.Along(route: Route, s: number): (number, number, number, boolean, number, number)
	local points = route.Points
	local along = math.clamp(s, 0, route.Length)
	local i = math.clamp(math.floor(along / W.Step) + 1, 1, #points - 1)
	local a, b = points[i], points[i + 1]
	local size = math.min(W.Step, route.Length - (i - 1) * W.Step)
	local k = if size > 1e-6 then math.clamp((along - (i - 1) * W.Step) / size, 0, 1) else 1
	local dx, dz = b.X - a.X, b.Z - a.Z
	local flat = math.max(1e-6, math.sqrt(dx * dx + dz * dz))
	return a.X + dx * k, a.Y + (b.Y - a.Y) * k, a.Z + dz * k, if k < 0.5 then a.Floor else b.Floor, dx / flat, dz / flat
end

function TapRules.Pieces(points: { Node }, loose: number, most: number): { { number } }
	-- todos os pontos do meio cabem num pedaço reto de i a j?
	local function straight(i: number, j: number): boolean
		local a, b = points[i], points[j]
		local size = far(a, b)
		if size > most then
			return false
		end
		for m = i + 1, j - 1 do
			local p = points[m]
			local k = ((p[1] - a[1]) * (b[1] - a[1]) + (p[2] - a[2]) * (b[2] - a[2]) + (p[3] - a[3]) * (b[3] - a[3])) / math.max(1e-6, size * size)
			if far(p, between(a, b, math.clamp(k, 0, 1))) > loose then
				return false
			end
		end
		return true
	end
	local out, i = {}, 1
	while i < #points do
		local j = i + 1
		while j < #points and straight(i, j + 1) do
			j += 1
		end
		table.insert(out, { i, j })
		i = j
	end
	return out
end

return TapRules
