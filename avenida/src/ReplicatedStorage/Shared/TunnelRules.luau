--[[
	TunnelRules: as contas do túnel da casa (Config.Tunnel), sem Roblox (o Lune testa). Quem cobra, conta o tempo e leva a pessoa é o servidor
	(Game/Tunnel); a tela só mostra.
	`state` é o campo Tunnel do save: { Level = as paradas inauguradas (0 a 6), Digging = o segundo Unix em que a próxima fica pronta (0 = parado) }.
	A obra que acabou continua no save, com a hora no passado, até a pessoa a ver: já leva, e é ela que acende o "!" da Base e a linha do cartão da volta.
	  TunnelRules.Clean(state, agora?)          - o que veio do save, sem nada torto (sempre uma tabela nova). Com a hora, a obra nunca passa do tempo dela
	  TunnelRules.Open(state, agora)            - até que parada já se viaja
	  TunnelRules.Left(state, agora)            - quantos segundos faltam para a próxima ficar pronta; nil = ninguém cavando
	  TunnelRules.News(state, agora)            - a parada que ficou pronta e a pessoa ainda não viu, ou nil
	  TunnelRules.Settle(state, agora)          - inaugura: devolve a parada, ou nil (nada pronto, ou já inaugurada)
	  TunnelRules.Next(state)                   - a próxima que não foi inaugurada; nil = linha completa
	  TunnelRules.Full(state)                   - tem as seis inauguradas?
	  TunnelRules.Price(parada, nível)          - quanto a obra dela custa para quem está nesse nível da base (LevelRules.Price)
	  TunnelRules.Dig(state, parada, casa, carteira, agora, nível) -> preço ou (nil, motivo)   começa a obra no state. Cobrar é de quem chama. O pedido diz QUAL
	                                              parada quer: repetido ou atrasado, ele não paga a seguinte
	  TunnelRules.Refuse(ask) -> motivo?        - pode viajar agora? nil = pode
	  TunnelRules.Middle(zona) / Spot(pontos, zona)   - o x do meio da zona; o ponto dela mais perto dele
	  TunnelRules.Saves(casa, bueiro, velocidade)     - quantos segundos antes a pessoa chega (a pé, da base até o bueiro, menos a viagem)
	  TunnelRules.Span(segundos)                - o tempo de uma obra por extenso: "20 min", "3 h", "1 h 30 min"
	  TunnelRules.Encode(state) / Decode(texto) - o que aparece no alçapão, num atributo do terreno (quem visita também vê)
]]

local Config = require(script.Parent.Config)
local LevelRules = require(script.Parent.LevelRules)

local TunnelRules = {}

export type State = { Level: number, Digging: number }
export type Point = { X: number, Z: number, Zone: number? }
export type Ask = {
	Own: boolean?, Near: boolean?, -- está na própria casa; está no alçapão
	House: number?, Stop: any, Open: number, Wait: number?, -- Wait = quantos segundos faltam da espera
	Carrying: boolean?, Mala: boolean?, Chased: boolean?, Knocked: boolean?, Jailed: boolean?, Busy: boolean?,
}

local C = Config.Tunnel
local LAST = #C.Stops
TunnelRules.Last = LAST
-- a cor de cada parada, na placa e no mapa das linhas
TunnelRules.Color = { 0x62D26F, 0x2FC4F2, 0xFFA63D, 0xFF62C4, 0xB487FF, 0xFFD84F }

-- um número de verdade, inteiro e nunca negativo; o resto (nil, texto, NaN, infinito) vira 0
local function whole(value: any): number
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then math.max(0, math.floor(value)) else 0
end

---------------------------------------------------------------------
-- O save e a obra
---------------------------------------------------------------------

function TunnelRules.Clean(raw: any, now: number?): State
	local box = if type(raw) == "table" then raw else {}
	local level = math.min(whole(box.Level), LAST)
	local digging = if level >= LAST then 0 else whole(box.Digging)
	if now and digging > now then
		digging = math.min(digging, now + C.Stops[level + 1].Time)
	end
	return { Level = level, Digging = digging }
end

function TunnelRules.News(state: State, now: number): number?
	return if state.Digging > 0 and state.Digging <= now and state.Level < LAST then state.Level + 1 else nil
end

function TunnelRules.Open(state: State, now: number): number
	return TunnelRules.News(state, now) or state.Level
end

function TunnelRules.Left(state: State, now: number): number?
	return if state.Digging > now then state.Digging - now else nil
end

function TunnelRules.Settle(state: State, now: number): number?
	local stop = TunnelRules.News(state, now)
	if stop then
		state.Level, state.Digging = stop, 0
	end
	return stop
end

function TunnelRules.Next(state: State): number?
	return if state.Level < LAST then state.Level + 1 else nil
end

function TunnelRules.Full(state: State): boolean
	return state.Level >= LAST
end

function TunnelRules.Price(stop: number, level: number): number
	return LevelRules.Price(C.Stops[stop].Price, level)
end

function TunnelRules.Dig(state: State, stop: any, house: any, wallet: any, now: number, level: number): (number?, string?)
	if TunnelRules.Left(state, now) then
		return nil, "TUNNEL_DIGGING"
	end
	local open = TunnelRules.Open(state, now)
	if open >= LAST then
		return nil, "MAX_LEVEL"
	elseif stop ~= open + 1 then
		return nil, "TUNNEL_ORDER"
	elseif whole(house) < C.House then
		return nil, "TUNNEL_HOUSE"
	end
	local price = TunnelRules.Price(stop, level)
	if whole(wallet) < price then
		return nil, "NO_MONEY"
	end
	state.Level, state.Digging = open, now + C.Stops[stop].Time
	return price, nil
end

---------------------------------------------------------------------
-- A viagem
---------------------------------------------------------------------

-- na ordem em que a resposta ensina mais: primeiro o que ela tem de largar, por último a espera
function TunnelRules.Refuse(ask: Ask): string?
	if ask.Own ~= true then
		return "TUNNEL_NOT_YOURS"
	elseif ask.Near ~= true then
		return "TUNNEL_FAR"
	elseif ask.Carrying or ask.Mala then
		return "TUNNEL_BAG"
	elseif ask.Chased then
		return "TUNNEL_CHASED"
	elseif ask.Jailed or ask.Knocked or ask.Busy then
		return "TUNNEL_NOT_NOW"
	elseif whole(ask.House) < C.House then
		return "TUNNEL_HOUSE"
	end
	local stop = ask.Stop
	if type(stop) ~= "number" or stop % 1 ~= 0 or stop < 1 or stop > ask.Open then
		return "TUNNEL_CLOSED"
	elseif (ask.Wait or 0) > 0 then
		return "TUNNEL_WAIT"
	end
	return nil
end

function TunnelRules.Middle(zone: number): number
	return Config.Map.AvenueStartX + (zone - 0.5) * Config.Map.ZoneLength
end

function TunnelRules.Spot(points: { Point }, zone: number): number?
	local best, near = nil :: number?, math.huge
	for i, p in points do
		local d = math.abs(p.X - TunnelRules.Middle(zone))
		if p.Zone == zone and d < near then
			best, near = i, d
		end
	end
	return best
end

function TunnelRules.Saves(home: Point, spot: Point, speed: any): number
	local pace = if type(speed) == "number" and speed == speed and speed > 0 and speed < math.huge then speed else Config.Treadmill.Base
	local mouth = C.Mouth
	local function far(ax: number, az: number, bx: number, bz: number): number
		return math.sqrt((ax - bx) ^ 2 + (az - bz) ^ 2)
	end
	local walk = far(home.X, home.Z, mouth[1], mouth[2]) + far(mouth[1], mouth[2], spot.X, spot.Z)
	return math.max(0, math.floor(walk / pace - C.Ride + 0.5))
end

function TunnelRules.Span(seconds: any): string
	local minutes = math.ceil(whole(seconds) / 60)
	local hours, rest = minutes // 60, minutes % 60
	return if hours == 0 then rest .. " min" elseif rest == 0 then hours .. " h" else hours .. " h " .. rest .. " min"
end

---------------------------------------------------------------------
-- O texto do terreno
---------------------------------------------------------------------

-- "3|1798200050": as paradas inauguradas e a hora da obra
function TunnelRules.Encode(state: any): string
	local clean = TunnelRules.Clean(state)
	return string.format("%d|%d", clean.Level, clean.Digging)
end

function TunnelRules.Decode(text: any): State
	local level, digging = string.match(if type(text) == "string" then text else "", "^(%d+)|(%d+)$")
	return TunnelRules.Clean({ Level = tonumber(level), Digging = tonumber(digging) })
end

return TunnelRules
