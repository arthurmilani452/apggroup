-- Regras do combate (GDD 10). Puro: sem serviços do Roblox.
local Config = require(script.Parent.Config)
local Formulas = require(script.Parent.Formulas)

local CombatRules = {}

-- a, v = { Id, Knocked, ProtectedUntil, InPlaza, Carrying }
function CombatRules.CanHit(a, v, now: number): boolean
	if a.Id == v.Id or a.Knocked or a.Carrying then
		return false
	end
	if v.Knocked or now < (v.ProtectedUntil or 0) then
		return false
	end
	if v.InPlaza and not v.Carrying then
		return false
	end
	return true
end

-- targetKind: "player" | "guard" | "gate"
function CombatRules.Damage(weaponId: string, star: number, victimIsOwnerAtHome: boolean, targetKind: string): number
	local dmg = Formulas.WeaponDamage(weaponId, star)
	if targetKind == "gate" then
		return dmg * (Config.Weapons[weaponId].GateMult or 1)
	elseif targetKind == "player" and victimIsOwnerAtHome then
		return dmg * Config.Combat.OwnerHomeMult
	end
	return dmg
end

function CombatRules.InCone(origin, look, target, range: number, coneDeg: number): boolean
	local dx, dy, dz = target.X - origin.X, target.Y - origin.Y, target.Z - origin.Z
	local dist = math.sqrt(dx * dx + dy * dy + dz * dz)
	if dist > range then
		return false
	end
	if dist == 0 then
		return true
	end
	local ll = math.sqrt(look.X * look.X + look.Y * look.Y + look.Z * look.Z)
	if ll == 0 then
		return false
	end
	local cos = (dx * look.X + dy * look.Y + dz * look.Z) / (dist * ll)
	return cos >= math.cos(math.rad(coneDeg / 2))
end

return CombatRules
