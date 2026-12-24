--[[
	VaultCamRules: as contas da câmera de segurança (StarterPlayerScripts/VaultCam). Puro (testado no Lune): só números. Os valores são do Config.VaultCam.
	  • VaultCamRules.May(distance, now, last) -> boolean   a TV aparece? (a pessoa está longe do cofre, e não acabou de aparecer)
	  • VaultCamRules.Static(t) -> 0 a 1                     quanto do chuvisco cobre a imagem: tudo ao ligar, um fiapo no meio, um soluço quando ele repara
	  • VaultCamRules.Squash(t) -> (x, y)                    o tamanho da imagem ao desligar: vira uma linha e depois um pontinho (1, 1 no resto)
	  • VaultCamRules.Rec(t) -> boolean                      a bolinha do REC está acesa?
	  • VaultCamRules.Door(t) -> graus                       a porta do cofre de quem rouba: abre com um pulo, espera e fecha
]]

local Config = require(script.Parent.Config)

local VaultCamRules = {}

local V = Config.VaultCam
local O = V.Open

function VaultCamRules.May(distance: number, now: number, last: number?): boolean
	return distance > V.Near and (last == nil or now - last >= V.Every)
end

function VaultCamRules.Static(t: number): number
	if t < V.On then
		return 1 - 0.88 * math.max(0, t / V.On) ^ 2
	end
	local hiccup = 1 - math.abs(t - 1.92) / 0.1 -- a imagem pula na hora em que ele repara na câmera
	return math.max(0.12, 0.7 * hiccup)
end

function VaultCamRules.Squash(t: number): (number, number)
	local u = (t - (V.Life - V.Off)) / V.Off
	if u <= 0 then
		return 1, 1
	elseif u < 0.6 then
		return 1, math.max(0.02, 1 - u / 0.6)
	end
	return math.max(0, 1 - (u - 0.6) / 0.4), 0.02
end

function VaultCamRules.Rec(t: number): boolean
	return t % 0.8 < 0.5
end

function VaultCamRules.Door(t: number): number
	if t <= 0 or t >= O.Life then
		return 0
	elseif t < O.Time then
		local u = t / O.Time - 1 -- chega passando um pouco do ponto e volta (Back)
		return O.Turn * (1 + 2.70158 * u ^ 3 + 1.70158 * u ^ 2)
	end
	local close = (t - (O.Life - O.Time)) / O.Time
	return if close <= 0 then O.Turn else O.Turn * (1 - close * close)
end

return VaultCamRules
