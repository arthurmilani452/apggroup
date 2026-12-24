--[[
	ClimaRules (ModuleScript em ReplicatedStorage > Shared): o clima maluco (Config.Clima), sem serviços do Roblox (testado no Lune). `now` é o relógio
	do servidor (Workspace:GetServerTimeNow): todo mundo, em qualquer servidor, faz a mesma conta.
	  ClimaRules.Kind(slot)               - o que acontece na vez de número `slot`
	  ClimaRules.At(now)                  - o que está valendo agora: tipo e quando começou (nil = nada)
	  ClimaRules.Next(now)                - o próximo: quando começa e o tipo
	  ClimaRules.Eta(now, next)           - quanto falta, só no último minuto (nil = ainda não é hora de contar)
	  ClimaRules.Sight(kind, radius)      - até onde a polícia enxerga a pessoa (nil = o normal dela)
	  ClimaRules.Lost(kind)               - quantos segundos antes ela desiste
	  A chuva de dinheiro:
	  ClimaRules.Prize(weapons)           - quanto vale cada nota das Waves juntas: uma viagem de roubo da zona da pessoa, somando exatamente isso
	  ClimaRules.Wave(age)                - quantas vezes já caiu nota (0 a Waves)
	  ClimaRules.Share(prize, wave)       - as notas daquela vez
	  ClimaRules.Spots(x, seed)           - onde caem, na avenida, perto de x
	  ClimaRules.Hover(x, now)            - onde o helicóptero para, com a pessoa em x e ele em now: na frente dela e nunca em cima de um arco
	  ClimaRules.Height(x)                - a altura do caminho dele em cada ponto da avenida
]]
local Config = require(script.Parent.Config)
local HeistBook = require(script.Parent.HeistBook)
local NoteRules = require(script.Parent.NoteRules)

local ClimaRules = {}

local C = Config.Clima
local M = C.Dinheiro

local function slotAt(now: number): number
	return math.floor((now - C.Offset) / C.Every)
end

function ClimaRules.Kind(slot: number): string
	return C.Order[slot % #C.Order + 1]
end

function ClimaRules.At(now: number): (string?, number?)
	local slot = slotAt(now)
	local start = slot * C.Every + C.Offset
	if now - start < C.Long then
		return ClimaRules.Kind(slot), start
	end
	return nil, nil
end

function ClimaRules.Next(now: number): (number, string)
	local slot = slotAt(now) + 1
	return slot * C.Every + C.Offset, ClimaRules.Kind(slot)
end

function ClimaRules.Eta(now: number, next: any): number?
	local left = (tonumber(next) or 0) - now
	return if left > 0 and left <= C.Counter then left else nil
end

function ClimaRules.Sight(kind: string?, radius: number?): number?
	if kind ~= "Pastel" then
		return radius
	end
	return math.min(radius or C.Pastel.Sight, C.Pastel.Sight)
end

function ClimaRules.Lost(kind: string?): number
	return if kind == "Pastel" then C.Pastel.Lost else 0
end

function ClimaRules.Prize(weapons: any): { number }
	local money = 0
	for _, heist in HeistBook.List() do
		if not heist.Big and HeistBook.Ready(heist, weapons) then
			money = math.max(money, heist.Money)
		end
	end
	return NoteRules.Split(math.max(money * M.Trips, M.Least), M.Waves * M.Notes)
end

function ClimaRules.Wave(age: number): number
	return math.clamp(math.floor((age - M.First) / M.Gap) + 1, 0, M.Waves)
end

function ClimaRules.Share(prize: { number }, wave: number): { number }
	local first = (wave - 1) * M.Notes
	return table.move(prize, first + 1, first + M.Notes, 1, {})
end

function ClimaRules.Spots(x: number, seed: number): { NoteRules.Point }
	local S = M.Street
	return NoteRules.Spread({
		X = math.clamp(x, S.From + M.Outer * 0.5, S.To - M.Outer * 0.5), Z = 0, Count = M.Notes, Inner = M.Inner, Outer = M.Outer, Gap = M.Apart, Seed = seed,
		Free = function(px: number, pz: number): boolean
			return px >= S.From and px <= S.To and math.abs(pz) <= S.Half
		end,
	})
end

-- o arco mais perto de x: um na entrada de cada zona e um no fim da avenida
local function archAt(x: number): number
	local Map = Config.Map
	return Map.AvenueStartX + math.clamp(math.round((x - Map.AvenueStartX) / Map.ZoneLength), 0, Map.ActiveZones) * Map.ZoneLength
end

function ClimaRules.Hover(x: number, now: number): number
	local Map, K = Config.Map, M.Chopper
	local clear = K.Arch.Flat + K.Arch.Ramp
	local first = Map.AvenueStartX
	local last = first + Map.ActiveZones * Map.ZoneLength
	local at = math.clamp(x + K.Ahead, first + clear, last - clear)
	local arch = archAt(at)
	if math.abs(at - arch) >= clear then
		return at
	end
	-- perto do arco ele espera de um lado; quando a pessoa passa por ele, pula para o outro (e só volta se ela voltar um bom pedaço)
	local pass = arch - clear - (if now > arch then K.Ahead / 2 else 0)
	return arch + (if x > pass then clear else -clear)
end

function ClimaRules.Height(x: number): number
	local Map, K = Config.Map, M.Chopper
	local A = K.Arch
	local zone = math.floor((x - Map.AvenueStartX) / Map.ZoneLength) + 1
	local base = if zone == K.Under.Zone then K.Under.High else K.High
	local p = math.clamp((A.Flat + A.Ramp - math.abs(x - archAt(x))) / A.Ramp, 0, 1)
	return base + (A.High - base) * p * p * (3 - 2 * p)
end

return ClimaRules
