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
	  ChaseLook.Place(angle, w, h, scale)     -> x, y (px) do centro da sirene numa tela w × h com as telas na escala `scale`: em volta do
	                                             personagem, sem tapar o dinheiro e os botões (à esquerda) nem o cartão da rota (em cima)
]]

local Config = require(script.Parent.Config)

local ChaseLook = {}

local S = Config.Police.Screen
local A = S.Arrow
local TOP = 58 -- a faixa dos botões do Roblox (UIKit.TOP_INSET)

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

function ChaseLook.Place(angle: number, w: number, h: number, scale: number): (number, number)
	local a = math.rad(angle)
	local half = A.Size * scale / 2
	local x, y = w * (0.5 + A.Rx * math.sin(a)), h * (0.5 - A.Ry * math.cos(a))
	y = math.max(y, (if h > w then h * A.Tall else TOP + A.Card * scale) + half)
	if y - half < TOP + A.Column[2] * scale then
		x = math.max(x, A.Column[1] * scale + half)
	end
	return x, y
end

return ChaseLook
