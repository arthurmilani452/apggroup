-- Regras da invasão (GDD 6.1 a 6.3). Puro: sem serviços do Roblox; `now` sempre vem de fora.
-- Estado de uma porta (um por terreno):
--   Removed          pontos de segurança já derrubados
--   Working          { [invasorId] = { Points, StartedAt } } decodificadores encaixados
--   LastProgress     instante do último decodificador completo
--   Open, OpenUntil  porta aberta e até quando
--   ProtectedUntil   proteção depois de roubo
--   StoleThisOpening { [invasorId] = true, ou o andar } quem já pegou malote nesta abertura: do cofre, ou do tesouro de um andar (o número dele)
local Config = require(script.Parent.Config)
local Formulas = require(script.Parent.Formulas)

local InvasionRules = {}

function InvasionRules.new()
	return {
		Removed = 0,
		Working = {},
		LastProgress = 0,
		Open = false,
		OpenUntil = 0,
		ProtectedUntil = 0,
		StoleThisOpening = {},
	}
end

-- owned = { [decoderId] = quantidade }. O menor que sozinho cobre `missing`; senão o maior que tem.
function InvasionRules.PickDecoder(owned, missing: number): string?
	local bestCover, bestCoverPts = nil, math.huge
	local biggest, biggestPts = nil, -math.huge
	for id, count in owned do
		local def = Config.Decoders[id]
		if count <= 0 or not def or not def.Enabled then
			continue
		end
		local pts = def.Points
		if pts >= missing and pts < bestCoverPts then
			bestCover, bestCoverPts = id, pts
		end
		if pts > biggestPts then
			biggest, biggestPts = id, pts
		end
	end
	return bestCover or biggest
end

function InvasionRules.IsOpen(s, security: number, now: number): boolean
	return security == 0 or now < s.OpenUntil
end

function InvasionRules.VaultLocked(s, now: number): boolean
	return next(s.Working) ~= nil or now < s.OpenUntil
end

-- O dono saiu com a porta aberta depois de um roubo (antes de ela fechar)? Devolve até quando fica a proteção
-- (o instante em que a porta fecharia + ProtectAfterSteal), ou nil se não há o que gravar.
function InvasionRules.ProtectionOnLeave(s, inv): number?
	if s.Open and next(s.StoleThisOpening) ~= nil then
		return math.max(s.ProtectedUntil, s.OpenUntil + inv.ProtectAfterSteal)
	end
	return nil
end

function InvasionRules.CanStart(s, security: number, now: number, isOwner: boolean, shieldActive: boolean): (boolean, string?)
	if isOwner then
		return false, "OWNER"
	end
	if shieldActive then
		return false, "SHIELD"
	end
	if now < s.ProtectedUntil then
		return false, "PROTECTED"
	end
	if now < s.OpenUntil then
		return false, "OPEN"
	end
	if security == 0 then
		return false, "NO_SECURITY"
	end
	return true, nil
end

-- um decodificador por invasor por vez
function InvasionRules.Start(s, invaderId, points: number, now: number): boolean
	if s.Working[invaderId] then
		return false
	end
	s.Working[invaderId] = { Points = points, StartedAt = now }
	return true
end

-- decodificador perdido: não conta pontos
function InvasionRules.Cancel(s, invaderId)
	s.Working[invaderId] = nil
end

-- quanto da segurança já caiu, contando o que os decodificadores de agora já trabalharam (só para mostrar: quem conta é o Tick)
function InvasionRules.Progress(s, now: number): number
	local sum = s.Removed
	for _, w in s.Working do
		sum += math.clamp((now - w.StartedAt) / Config.Invasion.SecondsPerPoint, 0, w.Points)
	end
	return sum
end

-- quantas travas já soltaram com esse tanto de pontos. points = os pontos de cada vaga, de baixo para cima; soltam de cima (a mais fraca)
-- para baixo
function InvasionRules.LocksOut(points: { number }, progress: number): number
	local out, need = 0, 0
	for k = #points, 1, -1 do
		need += points[k]
		if progress < need - 1e-6 then
			break
		end
		out += 1
	end
	return out
end

function InvasionRules.Tick(s, security: number, now: number): string?
	local inv = Config.Invasion
	for id, w in s.Working do
		if now >= w.StartedAt + w.Points * inv.SecondsPerPoint then
			s.Working[id] = nil
			s.Removed += w.Points
			s.LastProgress = now
		end
	end

	if s.Open then
		if now >= s.OpenUntil then
			s.Open = false
			s.Removed = 0
			s.Working = {}
			if next(s.StoleThisOpening) ~= nil then
				s.ProtectedUntil = now + inv.ProtectAfterSteal
			end
			s.StoleThisOpening = {}
			return "closed"
		end
		return nil
	end

	if security > 0 and s.Removed >= security then
		s.Open = true
		s.OpenUntil = now + inv.OpenFor
		s.StoleThisOpening = {}
		return "opened"
	end

	if s.Removed > 0 and now >= s.LastProgress + inv.ResetAfter then
		s.Removed = 0
		return "reset"
	end
	return nil
end

-- devolve o valor do malote ou 0; um por invasor por abertura
function InvasionRules.TrySteal(s, invaderId, vault: number, now: number): number
	if not s.Open or now >= s.OpenUntil or s.StoleThisOpening[invaderId] then
		return 0
	end
	local amount = Formulas.StealAmount(vault)
	if amount <= 0 then
		return 0
	end
	s.StoleThisOpening[invaderId] = true
	return amount
end

-- o tesouro de um andar (Shared/FloorRules): o mesmo malote único por invasor por abertura, e no máximo `most` deles ao todo. Devolve se levou e, se não, por quê
function InvasionRules.TryFloor(s, invaderId, floor: number, most: number, now: number): (boolean, string?)
	if not s.Open or now >= s.OpenUntil then
		return false, "DOOR_LOCKED"
	elseif s.StoleThisOpening[invaderId] then
		return false, "ALREADY_STOLE"
	end
	local taken = 0
	for _, what in s.StoleThisOpening do
		taken += if type(what) == "number" then 1 else 0
	end
	if taken >= most then
		return false, "FLOOR_LIMIT"
	end
	s.StoleThisOpening[invaderId] = floor
	return true, nil
end

-- o dono saiu: com invasão em andamento, 40% do cofre se divide entre os invasores no terreno
function InvasionRules.OwnerLeft(s, vault: number, invadersOnPlot, now: number)
	local shares = {}
	local count = #invadersOnPlot
	if count == 0 then
		return shares
	end
	local inProgress = next(s.Working) ~= nil or s.Removed > 0 or now < s.OpenUntil
	if not inProgress then
		return shares
	end
	local each = math.floor(Formulas.StealAmount(vault) / count)
	if each <= 0 then
		return shares
	end
	for _, id in invadersOnPlot do
		shares[id] = each
	end
	return shares
end

return InvasionRules
