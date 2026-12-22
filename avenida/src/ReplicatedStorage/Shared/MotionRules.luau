--[[
	MotionRules (ModuleScript em ReplicatedStorage > Shared)
	As regras do movimento e do som das telas, sem serviços do Roblox (testadas no Lune). Os números ficam em Config.UI.Motion.
	  MotionRules.Less(escolha, sistema)      - "Menos movimento" vale? A escolha dos Ajustes manda; sem escolha, o aparelho
	  MotionRules.Rest(emCima, menos)         - tamanho do botão parado (cresce um pouco com o mouse em cima)
	  MotionRules.Pressed(menos)              - tamanho do botão apertado
	  MotionRules.Peak()                      - o maior tamanho a que a mola chega ao soltar (não pode passar de Peak do Config)
	  MotionRules.Allowed(agora, antes, folga) - já passou a folga? (o mesmo som, ou outra compra)
	  MotionRules.PressSound(esperando, indisponível, som) - o som do toque num botão, ou nil
	  MotionRules.Count(de, até, parte)       - número contando: começa rápido, chega devagar e termina exato
]]
local Config = require(script.Parent.Config)

local MotionRules = {}

local M = Config.UI.Motion
local BACK_OVERSHOOT = 0.1 -- o quanto o Enum.EasingStyle.Back passa do alvo, em partes do caminho

function MotionRules.Less(choice: any, system: any): boolean
	if type(choice) == "boolean" then
		return choice
	end
	return system == true
end

function MotionRules.Rest(hovering: boolean, less: boolean): number
	return if hovering and not less then M.Hover else 1
end

function MotionRules.Pressed(less: boolean): number
	return if less then 1 else M.Press
end

function MotionRules.Peak(): number
	return M.Hover + (M.Hover - M.Press) * BACK_OVERSHOOT
end

function MotionRules.Allowed(now: number, previous: number?, gap: number): boolean
	return previous == nil or now >= previous + gap
end

function MotionRules.PressSound(busy: boolean, disabled: boolean, sound: string?): string?
	if busy then
		return nil
	end
	return if disabled then "UiDeny" else sound or "UiPress"
end

function MotionRules.Count(from: number, to: number, alpha: number): number
	if alpha >= 1 then
		return to
	end
	local a = math.max(alpha, 0)
	return math.floor(from + (to - from) * (1 - (1 - a) ^ 3) + 0.5)
end

return MotionRules
