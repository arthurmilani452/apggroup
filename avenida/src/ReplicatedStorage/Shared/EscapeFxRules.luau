--[[
	EscapeFxRules: as contas dos efeitos da fuga (F-7). Puro (sem serviços nem tipos do Roblox; testado no Lune).
	  • Cloud(count)                       - as bolas da nuvem de fumaça, para uma nuvem de raio 1 apoiada no chão (y = 0):
	                                         { X, Y, Z, R (raio), Layer (1 = baixo, 2 = meio, 3 = alto), Order }
	  • Puff(t, seconds, delay, cfg, calm) - (tamanho, sumiço) da bola `delay` s depois da primeira: nasce com um pulinho e, no fim,
	                                         encolhe e some (sumiço de 0 a 1). calm = "menos movimento": só aparece e some
	  • Arc(u)                             - o arco de um pulo, 0 nas pontas e 1 no meio
	  • Hop(u, cfg)                        - a altura do pulo para dentro do esconderijo: sobe cfg.Arc e, na lixeira, acaba cfg.Sink abaixo do chão
	  • Lid(t, hold, cfg)                  - a tampa da lixeira, em graus além do jeito dela: abre em cfg.Up s, bate em `hold` s e dá um pulinho
	  • Lean(rate, cfg)                    - quanto o corpo tomba no skate, com a curva em rad/s (+ = esquerda)
	  • Ease(now, goal, speed, dt)         - `now` andando para `goal` (sem passar dele)
	  • YawTurn(from, to)                  - de um rumo ao outro pelo lado mais curto (rad)
]]

local EscapeFxRules = {}

export type Ball = { X: number, Y: number, Z: number, R: number, Layer: number, Order: number }

-- uma bola grande no meio, uma roda embaixo, outra menor em cima e uma no topo: de longe, uma nuvem de desenho
function EscapeFxRules.Cloud(count: number): { Ball }
	local n = math.max(4, math.floor(count))
	local list: { Ball } = { { X = 0, Y = 0.4, Z = 0, R = 0.56, Layer = 2, Order = 0 } }
	local upper = if n >= 10 then math.floor((n - 2) * 0.36 + 0.5) else 0
	local lower = n - 2 - upper
	for i = 1, lower do
		local a = (i - 1) / lower * math.pi * 2 + 0.3
		local wobble = math.sin(i * 2.4) -- cada bola de um tamanho, sempre igual
		local d = 0.64 + 0.04 * wobble
		local r = (if n >= 10 then 0.33 else 0.42) + 0.04 * wobble
		table.insert(list, { X = math.cos(a) * d, Y = r * 0.72, Z = math.sin(a) * d, R = r, Layer = 1, Order = i })
	end
	for i = 1, upper do
		local a = (i - 1) / upper * math.pi * 2 + 0.9
		local r = 0.31 + 0.03 * math.cos(i * 1.7)
		table.insert(list, { X = math.cos(a) * 0.4, Y = 0.66, Z = math.sin(a) * 0.4, R = r, Layer = 3, Order = lower + i })
	end
	table.insert(list, { X = 0.05, Y = 0.88, Z = -0.04, R = 0.32, Layer = 3, Order = n - 1 })
	return list
end

function EscapeFxRules.Puff(t: number, seconds: number, delay: number, cfg: { Pop: number, Fade: number }, calm: boolean): (number, number)
	local fade = math.min(cfg.Fade, seconds / 2)
	local left = seconds - t
	local gone = if left < fade then 1 - math.clamp(left / fade, 0, 1) else 0
	local u = math.clamp((t - delay) / cfg.Pop, 0, 1)
	if calm then
		return if u > 0 then 1 else 0, math.max(1 - u, gone)
	end
	-- a mola: passa um pouco de 1 e volta
	local k = 1.7
	local size = if u <= 0 then 0 else 1 + (k + 1) * (u - 1) ^ 3 + k * (u - 1) ^ 2
	return math.max(0, size) * (1 - 0.35 * gone), gone
end

function EscapeFxRules.Arc(u: number): number
	u = math.clamp(u, 0, 1)
	return 4 * u * (1 - u)
end

function EscapeFxRules.Hop(u: number, cfg: { Arc: number, Sink: number? }): number
	u = math.clamp(u, 0, 1)
	return EscapeFxRules.Arc(u) * cfg.Arc - (cfg.Sink or 0) * u ^ 3
end

function EscapeFxRules.Lid(t: number, hold: number, cfg: { Open: number, Up: number, Down: number, Bounce: number }): number
	if t < hold then
		local u = math.clamp(t / cfg.Up, 0, 1)
		return cfg.Open * (1 - (1 - u) ^ 2)
	end
	local u = (t - hold) / cfg.Down
	return if u < 1 then cfg.Open * (1 - u * u) else cfg.Open * cfg.Bounce * EscapeFxRules.Arc(u - 1)
end

function EscapeFxRules.Lean(rate: number, cfg: { Lean: number, LeanRate: number }): number
	if rate ~= rate then
		return 0
	end
	return math.clamp(rate * cfg.LeanRate, -cfg.Lean, cfg.Lean)
end

function EscapeFxRules.Ease(now: number, goal: number, speed: number, dt: number): number
	return now + (goal - now) * (1 - math.exp(-speed * math.max(0, dt)))
end

function EscapeFxRules.YawTurn(from: number, to: number): number
	return (to - from + math.pi) % (2 * math.pi) - math.pi
end

return EscapeFxRules
