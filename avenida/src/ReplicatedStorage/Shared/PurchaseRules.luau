-- Regras de compra (GDD 5, 9). Puro: sem serviços do Roblox. `profile` é a tabela do save.
local Config = require(script.Parent.Config)
local Formulas = require(script.Parent.Formulas)

local PurchaseRules = {}

local LEVELS = { House = true, Fence = true, Farm = true, Speed = true, Stamina = true }

-- devolve (ok, custo, motivo)
function PurchaseRules.Validate(profile, kind: string, id: string?)
	local money, parts = 0, 0
	if LEVELS[kind] then
		local cost = Formulas.UpgradeCost(kind, (profile[kind] or 0) + 1)
		if cost == nil then
			return false, nil, "MAX_LEVEL"
		end
		money = cost
	elseif kind == "Piston" or kind == "Decoder" then
		local def = id and (if kind == "Piston" then Config.Pistons[id] else Config.Decoders[id])
		if def == nil then
			return false, nil, "NOT_FOR_SALE"
		elseif not def.Enabled then
			return false, nil, "DISABLED"
		elseif def.Price == nil then
			return false, nil, "NOT_FOR_SALE"
		end
		money = def.Price
	elseif kind == "Weapon" or kind == "Star" then
		local def = id and Config.Weapons[id]
		if def == nil then
			return false, nil, "NOT_FOR_SALE"
		elseif not def.Enabled then
			return false, nil, "DISABLED"
		end
		local owned = profile.Weapons[id]
		if kind == "Weapon" then
			if owned then
				return false, nil, "OWNED"
			end
			if def.Blueprint and not profile.Blueprints[id] then
				return false, nil, "NEED_BLUEPRINT"
			end
			money = def.Price
		else
			if not owned then
				return false, nil, "NOT_OWNED"
			end
			if owned >= Config.Stars.MaxTest then
				return false, nil, "MAX_LEVEL"
			end
			money, parts = Formulas.StarCost(id, owned + 1)
		end
	else
		return false, nil, "NOT_FOR_SALE"
	end
	if profile.Wallet < money then
		return false, nil, "NO_MONEY"
	end
	if profile.Parts < parts then
		return false, nil, "NO_PARTS"
	end
	return true, { Money = money, Parts = parts }, nil
end

-- valida de novo e aplica; devolve (ok, motivo?)
function PurchaseRules.Apply(profile, kind: string, id: string?): (boolean, string?)
	local ok, cost, reason = PurchaseRules.Validate(profile, kind, id)
	if not ok or cost == nil then
		return false, reason
	end
	profile.Wallet = math.max(0, profile.Wallet - cost.Money)
	profile.Parts = math.max(0, profile.Parts - cost.Parts)
	-- nível ou contador ausente conta como 0 (o Validate já tratou assim): nunca dá erro depois de cobrar
	if LEVELS[kind] then
		profile[kind] = (profile[kind] or 0) + 1
	elseif kind == "Piston" then
		profile.Pistons[id :: string] = (profile.Pistons[id :: string] or 0) + 1
	elseif kind == "Decoder" then
		profile.Decoders[id :: string] = (profile.Decoders[id :: string] or 0) + 1
	elseif kind == "Weapon" then
		profile.Weapons[id :: string] = 1
		profile.Blueprints[id :: string] = nil
	else
		profile.Weapons[id :: string] += 1
	end
	return true, nil
end

return PurchaseRules
