-- Regras do malote (GDD 8). Puro: sem serviços do Roblox; posições são tabelas com .X/.Y/.Z (ou Vector3).
local Config = require(script.Parent.Config)

local CarryRules = {}

-- maior deslocamento aceito entre duas checagens
function CarryRules.TeleportLimit(speed: number, dt: number): number
	local c = Config.Carry
	return (speed * c.TeleportSpeedMult + c.TeleportBase) * dt + c.TeleportExtra
end

-- track = { Strikes, LastPos, LastT }. Duas passadas seguidas acima do limite = "drop".
function CarryRules.Check(track, pos, t: number, speed: number): string
	local last, lastT = track.LastPos, track.LastT
	track.LastPos, track.LastT = pos, t
	if last == nil or lastT == nil then
		return "ok"
	end
	local dx, dy, dz = pos.X - last.X, pos.Y - last.Y, pos.Z - last.Z
	local dist = math.sqrt(dx * dx + dy * dy + dz * dz)
	if dist > CarryRules.TeleportLimit(speed, t - lastT) then
		track.Strikes += 1
		if track.Strikes >= Config.Carry.TeleportStrikes then
			track.Strikes = 0
			return "drop"
		end
	else
		track.Strikes = 0
	end
	return "ok"
end

-- tempo mínimo possível para percorrer a distância carregando (com folga para lag)
function CarryRules.MinDeliveryTime(distance: number, carrySpeed: number): number
	return distance / (carrySpeed * Config.Carry.DeliverySlack)
end

-- campo de Stats que a entrega soma, por tipo de registro
function CarryRules.StatFor(kind: string?): string
	if kind == "shop" then
		return "Robberies"
	elseif kind == "loot" then
		return "Loot"
	end
	return "Invasions"
end

-- saiu do cofre de quem está jogando? O da casa de um vizinho que está fora do jogo (m.Neighbor, Game/Neighbors) não tem para onde voltar: o dinheiro é
-- do jogo. Quem o pegar do chão leva, e com a polícia ou com o tempo ele some
local function owed(m): boolean
	return m.Kind == "invasion" and not m.Neighbor
end

function CarryRules.OnPickup(m, pickerId): string
	if owed(m) and m.VictimId == pickerId then
		return "return_to_vault"
	end
	return "carry"
end

-- quanto a mais recebe quem pega de volta o que um ladrão rival tirou da casa dele (Config.Rivals.Raid.Extra); o malote de gente volta como saiu
function CarryRules.Extra(m): number
	return if m.Kind == "invasion" and m.Rival then math.floor(m.Amount * Config.Rivals.Raid.Extra) else 0
end

function CarryRules.OnExpire(m): string
	if owed(m) then
		return "return_to_vault"
	end
	return "vanish"
end

-- nocaute dado pela polícia (parte C): o malote nunca fica no chão. Assalto some; invasão volta para o cofre da vítima;
-- item da vitrine volta para ela (se ainda for a rodada dele: quem decide é o Loot.Restore)
function CarryRules.OnPolice(m): string
	if owed(m) then
		return "return_to_vault"
	elseif m.Kind == "loot" then
		return "return_to_showcase"
	end
	return "vanish"
end

function CarryRules.Expired(pickedAt: number, now: number): boolean
	return now - pickedAt >= Config.Carry.MaxCarry
end

return CarryRules
