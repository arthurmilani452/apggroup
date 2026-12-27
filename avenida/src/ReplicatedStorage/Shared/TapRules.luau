--[[
	TapRules: as contas do GATO DA MÁQUINA (Config.Tap), sem Roblox (o Lune testa). "Fazer um gato" é puxar luz do vizinho: o gatinho mecânico
	mascarado morde a máquina de quem foi invadido e manda uma parte do que ela imprime para o cofre de quem o pôs. Quem decide é o servidor
	(Game/Tap); a tela só mostra o fio.
	  TapRules.Rate(vitima, ladrao)   - quanto ele puxa por segundo: Share da máquina da vítima, sem passar de Cap da máquina do próprio ladrão
	  TapRules.Wind(trazido)          - quantos segundos de corda ele precisa depois de voltar. trazido = o que trouxe, contado em segundos da máquina do ladrão
	  TapRules.Clean(save, agora)     - { Put, Brought, Ready } do save, sem nada torto (Ready = desde quando dá para pôr outro)
	  TapRules.Encode(lista) / Decode(texto) - os gatos ligados, no atributo Taps de ReplicatedStorage.Dispute: { Plot = a vítima, From = o ladrão, At, Until }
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

return TapRules
