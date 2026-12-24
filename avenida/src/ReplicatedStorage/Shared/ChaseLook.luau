--[[
	ChaseLook (ModuleScript em ReplicatedStorage > Shared): as contas da tela de quem é perseguido (StarterPlayerScripts/ChaseScreen).
	Puro: sem serviços do Roblox (testado no Lune: tests/chaselook_spec). Números no Config.Police.Screen.
	  ChaseLook.Tension(dist)                 -> 0 a 1: a distância do policial mais perto (nil = ninguém)
	  ChaseLook.Ease(value, goal, dt)         -> a tensão que anda até a de agora (Ease s para subir ou descer inteira)
	  ChaseLook.Beat(tension, low)            -> s entre as batidas do coração (nunca mais que 2,4 por segundo: cada lado da tela pisca
	                                             a metade disso, bem abaixo do que incomoda quem é sensível a luz piscando)
	  ChaseLook.Pulse(u)                      -> 0 a 1 ao longo de uma batida (u de 0 a 1): sobe depressa e cai devagar
	  ChaseLook.Edge(tension, pulse, low)     -> a transparência da beirada (pulse = nil: parada, no "menos movimento")
	  ChaseLook.Angle(dx, dz, lx, lz)         -> de que lado ele vem, em graus, no sentido do relógio: 0 = na frente, 90 = direita, 180 = atrás
	  ChaseLook.Place(angle, tela)            -> x, y (px) do centro da sirene na tela (HudLayout.Screen): em volta do personagem, embaixo do
	                                             cartão da rota e sem tapar os botões, o dinheiro e a fuga (se bater em algum, sai dele pelo lado mais curto)
]]

local Config = require(script.Parent.Config)
local HudLayout = require(script.Parent.HudLayout)

local ChaseLook = {}

local S = Config.Police.Screen
local A = S.Arrow

function ChaseLook.Tension(dist: number?): number
	return if dist then math.clamp((S.Far - dist) / (S.Far - S.Close), 0, 1) else 0
end

function ChaseLook.Ease(value: number, goal: number, dt: number): number
	local step = math.max(0, dt) / S.Ease
	return if goal > value then math.min(goal, value + step) else math.max(goal, value - step)
end

function ChaseLook.Beat(tension: number, low: boolean): number
	return if low then S.LowBeat else S.Beat[1] + (S.Beat[2] - S.Beat[1]) * math.clamp(tension, 0, 1)
end

function ChaseLook.Pulse(u: number): number
	u = u % 1
	return if u < 0.12 then u / 0.12 else (1 - (u - 0.12) / 0.88) ^ 2
end

function ChaseLook.Edge(tension: number, pulse: number?, low: boolean): number
	if tension <= 0 then
		return 1
	end
	local bright = if low then S.LowBright else S.Bright
	local lit = if pulse then S.Dim + (bright - S.Dim) * pulse else S.Still
	return 1 - (1 - lit) * math.min(1, 0.35 + tension * 0.65)
end

function ChaseLook.Angle(dx: number, dz: number, lx: number, lz: number): number
	return math.deg(math.atan2(-dx * lz + dz * lx, dx * lx + dz * lz))
end

-- a sirene em (x, y) bate no retângulo? Se bate, para onde sair dele andando o mínimo
local function push(x: number, y: number, half: number, tip: number, r: HudLayout.Rect): (number, number)
	local left, right, up, down = x + half - r.X, r.X + r.W - x + half, y + tip - r.Y, r.Y + r.H - y + tip
	local least = math.min(left, right, up, down)
	if least <= 0 then
		return 0, 0
	end
	if least == left then
		return -left, 0
	elseif least == right then
		return right, 0
	elseif least == up then
		return 0, -up
	end
	return 0, down
end

function ChaseLook.Place(angle: number, screen: HudLayout.Screen): (number, number)
	local a, w, h, scale = math.rad(angle), screen.W, screen.H, screen.Scale
	local half = A.Size * scale / 2
	local at = HudLayout.Of(screen)
	local x, y = w * (0.5 + A.Rx * math.sin(a)), math.max(h * (0.5 - A.Ry * math.cos(a)), at.CenterTop + A.Card * scale + half * A.Tip)
	for _, r in { at.Menu, at.Stats, HudLayout.EscapeRect(screen, 3) } do
		local dx, dy = push(x, y, half, half * A.Tip, r)
		x, y = x + dx, y + dy
	end
	return x, y
end

return ChaseLook
