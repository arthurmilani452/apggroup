--[[
	ShoeActs: os movimentos do TÊNIS DE OURO da esteira (Config.ShoeLook), sem Roblox (o Lune testa). Quem está com ele é o servidor que decide (Game/Crown,
	com o DisputeRules.Shoe); quem o mostra é o StarterPlayerScripts/ShoeFX. Ângulos em graus; o bico do modelo é -Z.
	  ShoeActs.Perch(modelo) -> (x, y)         onde a sola dele paira naquela esteira ("EsteiraGuarda3"), no frame dela
	  ShoeActs.Rest(t) -> { Up, Yaw, Wing }    parado: sobe e desce um tico, e de vez em quando bate as asas. Wing = quanto elas abrem
	  ShoeActs.Fly(t, de, até) -> { X, Y, Z, Yaw, Pitch, Wing, Down, Done }   o voo; de e até = { x, y, z, para onde o bico
	                                         olha }. Down = já chegou, falta só assentar
	  ShoeActs.Wings(graus) -> { [rótulo] = CFrame }   as asas abertas tanto, no frame do modelo (sem o tamanho)
	  ShoeActs.Walk() -> (x, z, no chão) -> { X, Z, Yaw, Side }?   quem está com ele anda: a pegada que nasce agora, se nasce uma
	  ShoeActs.Fade(idade) -> number           quanto a pegada já sumiu (0 a 1)
]]

local Config = require(script.Parent.Config)
local CrownRules = require(script.Parent.CrownRules)

local ShoeActs = {}

export type Rest = { Up: number, Yaw: number, Wing: number }
export type Flight = { X: number, Y: number, Z: number, Yaw: number, Pitch: number, Wing: number, Down: boolean, Done: boolean }
export type Print = { X: number, Z: number, Yaw: number, Side: number }

local L = Config.ShoeLook
local P = L.Print
local TURNS, LANDS = { 0.12, 0.62 }, { 0.78, 0.34 } -- no voo: quando ele se vira para onde vai (s), e quando se vira para a praça (antes do fim, s)
local LEAVES, STOPS = 0.22, 0.3 -- bate as asas parado antes de sair, e assenta depois de chegar (s)
local NOSE = 24 -- quanto o bico sobe e desce no arco (graus)
local BEAT, OPEN = 5.5, { 24, 24 } -- voando: batidas por segundo, e { o meio, quanto para cada lado }

local function smooth(value: number, a: number, b: number): number
	local k = math.clamp((value - a) / (b - a), 0, 1)
	return k * k * (3 - 2 * k)
end

local function toward(from: number, to: number, k: number): number
	return from + ((to - from + 180) % 360 - 180) * k
end

function ShoeActs.Perch(name: any): (number, number)
	local kind, n = string.match(if type(name) == "string" then name else "", "^(%a+)(%d+)$")
	local list = if kind then (L.Perch :: any)[kind] else nil
	local at = list and list[tonumber(n)] or L.Plain
	return at[1], at[2]
end

function ShoeActs.Rest(t: number): Rest
	local F, B = L.Flutter, L.Bob
	local turn = t % F[1]
	local on = smooth(turn, F[1] - F[2], F[1] - F[2] * 0.75) * (1 - smooth(turn, F[1] - F[2] * 0.3, F[1])) -- a batida de asas é no fim de cada volta
	return {
		Up = B[1] * math.sin(t * 2 * math.pi / B[2]) + F[5] * on,
		Yaw = L.Turn + 7 * math.sin(t * 2 * math.pi / 9),
		Wing = L.Fold[1] + L.Fold[2] * math.sin(t * 2 * math.pi / L.Fold[3]) + on * F[4] / 2 * (1 + math.sin(turn * 2 * math.pi * F[3])),
	}
end

function ShoeActs.Fly(t: number, from: { number }, to: { number }): Flight
	local last = L.Fly
	local u = smooth(t, LEAVES, last - STOPS)
	local x, y, z = CrownRules.Arc(from[1], from[2], from[3], to[1], to[2], to[3], u)
	local way = math.deg(math.atan2(from[1] - to[1], from[3] - to[3]))
	local yaw = toward(toward(from[4], way, smooth(t, TURNS[1], TURNS[2])), to[4], smooth(t, last - LANDS[1], last - LANDS[2] * 0.2))
	local wing = smooth(t, 0, 0.15) * (1 - smooth(t, last - 0.45, last))
	return {
		X = x, Y = y, Z = z, Yaw = yaw, Pitch = NOSE * math.sin(2 * math.pi * u), Down = u >= 1, Done = t >= last,
		Wing = L.Fold[1] * (1 - wing) + wing * (OPEN[1] + OPEN[2] * math.sin(t * 2 * math.pi * BEAT)),
	}
end

function ShoeActs.Wings(degrees: number): { [string]: CFrame }
	local out = {}
	for label, at in L.Wing :: { [string]: { number } } do
		local joint = CFrame.new(at[1], at[2], at[3])
		out[label] = joint * CFrame.Angles(0, 0, math.rad(if at[1] > 0 then -degrees else degrees)) * joint:Inverse()
	end
	return out
end

function ShoeActs.Walk(): (number, number, boolean) -> Print?
	local lastX: number?, lastZ, side = nil, 0, 1
	return function(x: number, z: number, grounded: boolean): Print?
		if not lastX then
			lastX, lastZ = x, z
			return nil
		end
		local dx, dz = x - lastX :: number, z - lastZ
		local way = math.sqrt(dx * dx + dz * dz)
		if way < P.Every then
			return nil
		end
		lastX, lastZ = x, z
		if way > P.Jump or not grounded then
			return nil
		end
		side = -side
		dx, dz = dx / way, dz / way
		return { X = x - dz * P.Side * side, Z = z + dx * P.Side * side, Yaw = math.deg(math.atan2(-dx, -dz)), Side = side }
	end
end

function ShoeActs.Fade(age: number): number
	return math.clamp((age - (P.Stay - P.Fade)) / P.Fade, 0, 1)
end

return ShoeActs
