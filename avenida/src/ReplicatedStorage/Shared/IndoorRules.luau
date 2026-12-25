--[[
	IndoorRules (ModuleScript em ReplicatedStorage > Shared): dentro das lojas, do Museu, do Banco e da casa ninguém passa do que dá para frear
	antes do balcão (Config.Indoors). Na rua não muda nada. Só contas, sem nada do Roblox: quem mede as lojas e escreve a velocidade é o servidor
	(Game/Indoors). Testado no Lune.
	  IndoorRules.In(box, x, y, z)                    o ponto está dentro da loja (box: a união dos cômodos dela, em studs do mundo)
	  IndoorRules.Entering(box, x, y, z, vx, vz)      ainda na calçada, mas daqui a Look s está lá dentro, e passou pela porta: já começa a frear.
	                                                  Quem corre pela rua, mesmo rente à parede da loja, não freia
	  IndoorRules.Top(boxes, home, loaded, x, y, z, vx, vz) -> number?   o teto que vale agora; nil = nenhum. home = está dentro de uma casa;
	                                                  loaded = com o malote, ou com alguém atrás
	  IndoorRules.Cap(speed, top)                     a velocidade com o teto
]]

local Config = require(script.Parent.Config)

local IndoorRules = {}

local I = Config.Indoors

export type Box = { X1: number, X2: number, Y1: number, Y2: number, Z1: number, Z2: number, DoorX: number?, DoorZ: number? }

function IndoorRules.In(box: Box, x: number, y: number, z: number): boolean
	return x >= box.X1 and x <= box.X2 and y >= box.Y1 and y <= box.Y2 and z >= box.Z1 and z <= box.Z2
end

function IndoorRules.Entering(box: Box, x: number, y: number, z: number, vx: number, vz: number): boolean
	local dx, dz = vx * I.Look, vz * I.Look
	if not IndoorRules.In(box, x + dx, y, z + dz) then
		return false
	end
	if not (box.DoorX and box.DoorZ) then
		return true
	end
	-- o quanto o caminho dele passa perto do meio da porta
	local long = dx * dx + dz * dz
	local u = if long > 0 then math.clamp(((box.DoorX - x) * dx + (box.DoorZ - z) * dz) / long, 0, 1) else 0
	local ox, oz = box.DoorX - (x + dx * u), box.DoorZ - (z + dz * u)
	return ox * ox + oz * oz <= I.Door * I.Door
end

function IndoorRules.Top(boxes: { Box }, home: boolean, loaded: boolean, x: number, y: number, z: number, vx: number, vz: number): number?
	local inside = home
	for _, box in if home then {} else boxes do
		if IndoorRules.In(box, x, y, z) or IndoorRules.Entering(box, x, y, z, vx, vz) then
			inside = true
			break
		end
	end
	return if not inside then nil elseif loaded then I.Bag else I.Top
end

function IndoorRules.Cap(speed: number, top: number?): number
	return if top then math.min(speed, top) else speed
end

return IndoorRules
