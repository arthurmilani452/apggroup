--[[
	SpeedLook (ModuleScript em ReplicatedStorage > Shared): as contas do que se sente correndo (StarterPlayerScripts/SpeedFeel e Lens). Puro,
	testado no Lune (tests/speedlook_spec); os números são do Config.FX.Speed. v = a velocidade de verdade do corpo, em studs/s.
	  SpeedLook.Lens(v)                      graus que a câmera abre
	  SpeedLook.Sum(shares)                  a soma do que cada parte pede ({ nome = graus }), até o teto
	  SpeedLook.Wind(v)                      a força do vento (0 a 1): nada abaixo de 90 km/h, um fiozinho aí (nível 5 da esteira), tudo a 240
	  SpeedLook.Ease(now, goal, dt, up, down)  anda até goal sem degrau, igual a qualquer número de quadros por segundo
	  SpeedLook.Push(age)                    o empurrãozinho de um nível novo, age s depois (0 a 1)
	  SpeedLook.Tint(level, seed)            a cor de um risco: a da esteira desse nível, clareada (os finos quase brancos, os grossos mais da cor dela)
	  SpeedLook.Keep(tela)                   os lugares que o vento não pega (HudLayout.Screen): os botões, o dinheiro, o ataque, a fuga e os dedos
	  SpeedLook.Ways(w, h, rects)            os ângulos (rad, a partir do meio da tela) em que um risco cabe sem passar atrás desses lugares
	  SpeedLook.Streak(way, seed, u, w, h, wind)   um risco no ponto u (0 a 1) da vida dele: x, y do meio (px), o comprimento e a força. seed (0 a 1) = a
	                                       sorte dele; quanto mais forte o vento, mais para dentro da tela ele começa
	  SpeedLook.Lean(v)                      quanto o corpo inclina para a frente (rad)
	  SpeedLook.Legs(v)                      o ritmo da animação de corrida de quem anda a v: a conta do Roblox, que depois cresce devagar e tem teto
	  SpeedLook.Step(level) -> number?       qual efeito do pé esse nível da esteira ganhou (1 no 10, 2 no 20...); antes do primeiro, nil
	  SpeedLook.Feet()                       a memória de um par de pés
	  SpeedLook.Foot(feet, v, full, ground, now)   "Start" na arrancada, "Brake" na freada, ou nil. full = a velocidade dele correndo; now em segundos
]]

local Config = require(script.Parent.Config)
local HudLayout = require(script.Parent.HudLayout)
local TreadmillLook = require(script.Parent.TreadmillLook)

local SpeedLook = {}

export type Feet = { Slow: number?, Fast: number?, Rest: number }

local S = Config.FX.Speed
local W = S.Wind
local FAN = 120 -- quantos ângulos são experimentados em volta da tela

-- 0 em from (ou com número ruim), 1 em full
local function share(v: number, def: any): number
	if type(v) ~= "number" or v ~= v then
		return 0
	end
	return math.clamp((v - def.From) / (def.Full - def.From), 0, 1)
end

function SpeedLook.Lens(v: number): number
	return S.Lens.Open * share(v, S.Lens)
end

function SpeedLook.Sum(shares: { [string]: number }): number
	local sum = 0
	for _, degrees in shares do
		sum += degrees
	end
	return math.clamp(sum, 0, S.Lens.Max)
end

function SpeedLook.Wind(v: number): number
	local x = share(v, W)
	return if x > 0 then W.Least + (1 - W.Least) * x else 0
end

function SpeedLook.Lean(v: number): number
	return math.rad(S.Lean.Angle) * share(v, S.Lean)
end

function SpeedLook.Ease(now: number, goal: number, dt: number, up: number, down: number): number
	local time = if goal > now then up else down
	local value = goal + (now - goal) * math.exp(-math.max(0, dt) * 3 / time) -- em `time` s faltam 5%
	return if math.abs(value - goal) < 0.002 then goal else value
end

function SpeedLook.Push(age: number): number
	local P = S.Push
	if age <= 0 or age >= P.Time then
		return 0
	elseif age < P.Rise then
		return age / P.Rise
	end
	return (1 - (age - P.Rise) / (P.Time - P.Rise)) ^ 1.5
end

function SpeedLook.Tint(level: number, seed: number): { number }
	local color = Config.Treadmill.Stages[TreadmillLook.Stage(level)].Color
	local white = W.White[1] + (W.White[2] - W.White[1]) * math.clamp(seed, 0, 1)
	local out = {}
	for i = 1, 3 do
		out[i] = color[i] + (255 - color[i]) * white
	end
	return out
end

---------------------------------------------------------------------
-- Os riscos
---------------------------------------------------------------------

function SpeedLook.Keep(s: HudLayout.Screen): { HudLayout.Rect }
	local at = HudLayout.Of(s)
	local list = { at.Menu, at.Stats, HudLayout.EscapeRect(s, 3) }
	table.insert(list, at.Prize) -- nil quando a linha do próximo prêmio não cabe
	if s.Touch then
		table.insert(list, HudLayout.Attack(s))
		table.insert(list, HudLayout.Thumbs(s))
	end
	return list
end

-- do meio da tela até a borda, nesse ângulo (px)
local function reach(way: number, w: number, h: number): number
	local c, s = math.abs(math.cos(way)), math.abs(math.sin(way))
	return math.min(if c > 1e-6 then w / 2 / c else math.huge, if s > 1e-6 then h / 2 / s else math.huge)
end

-- o caminho do risco (do centro x, y para o lado c, s, de `from` até `to` px) encosta neste lugar? Conta exata: nem o canto de um botão pequeno escapa
local function crosses(x: number, y: number, c: number, s: number, from: number, to: number, box: HudLayout.Rect): boolean
	for _, side in { { x, c, box.X - W.Pad, box.X + box.W + W.Pad }, { y, s, box.Y - W.Pad, box.Y + box.H + W.Pad } } do
		local at, way, low, high = side[1], side[2], side[3], side[4]
		if math.abs(way) < 1e-6 then
			if at <= low or at >= high then
				return false
			end
		else
			local a, b = (low - at) / way, (high - at) / way
			from, to = math.max(from, math.min(a, b)), math.min(to, math.max(a, b))
		end
	end
	return from < to
end

function SpeedLook.Ways(w: number, h: number, rects: { HudLayout.Rect }): { number }
	local ways = {}
	for i = 0, FAN - 1 do
		local way = (i + 0.5) / FAN * 2 * math.pi
		local c, s, long = math.cos(way), math.sin(way), reach(way, w, h)
		local free = math.abs(c * long) >= w / 2 * W.Middle
		for _, box in rects do
			free = free and not crosses(w / 2, h / 2, c, s, long * W.Near[2], long * 1.1, box)
		end
		if free then
			table.insert(ways, way)
		end
	end
	return ways
end

function SpeedLook.Streak(way: number, seed: number, u: number, w: number, h: number, wind: number): (number, number, number, number)
	local rim = reach(way, w, h)
	local near = W.Near[1] + (W.Near[2] - W.Near[1]) * math.clamp(wind, 0, 1)
	local long = math.min(w, h) * (W.Long[1] + (W.Long[2] - W.Long[1]) * seed)
	local r = rim * (near + (W.Far - near) * u) + long / 2 -- a ponta de dentro é que anda de Near a Far
	return w / 2 + math.cos(way) * r, h / 2 + math.sin(way) * r, long, math.min(1, 1.7 * math.sin(math.pi * math.clamp(u, 0, 1)))
end

---------------------------------------------------------------------
-- Os pés
---------------------------------------------------------------------

function SpeedLook.Legs(v: number): number
	local L = S.Legs
	local rate = math.max(0, if type(v) == "number" and v == v then v else 0) * L.Rate
	return math.min(if rate > L.Full then L.Full + (rate - L.Full) * L.Share else rate, L.Max)
end

function SpeedLook.Step(level: any): number?
	local n = math.min(math.floor((tonumber(level) or 0) / S.Steps.Every), #S.Steps.List)
	return if n >= 1 then n else nil
end

function SpeedLook.Feet(): Feet
	return { Slow = nil, Fast = nil, Rest = -math.huge }
end

function SpeedLook.Foot(feet: Feet, v: number, full: number, ground: boolean, now: number): string?
	local D = S.Dust
	local slow, fast = v <= full * D.Slow, v >= full * D.Go and v >= D.Min
	local what = nil
	if fast and feet.Slow and now - feet.Slow <= D.Time then
		what = "Start"
	elseif slow and feet.Fast and now - feet.Fast <= D.Time then
		what = "Brake"
	end
	if slow then
		feet.Slow, feet.Fast = now, nil
	elseif fast then
		feet.Fast, feet.Slow = now, nil
	end
	if not what or not ground or now - feet.Rest < D.Rest then
		return nil
	end
	feet.Rest = now
	return what
end

return SpeedLook
