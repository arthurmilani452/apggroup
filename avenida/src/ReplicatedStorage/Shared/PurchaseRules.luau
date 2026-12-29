-- Regras de compra (GDD 5, 9). Puro: sem serviços do Roblox. `profile` é a tabela do save.
local Config = require(script.Parent.Config)
local Formulas = require(script.Parent.Formulas)
local HomeGuardRules = require(script.Parent.HomeGuardRules)
local LevelRules = require(script.Parent.LevelRules)
local MintLook = require(script.Parent.MintLook)
local TreadmillRules = require(script.Parent.TreadmillRules)

local PurchaseRules = {}

-- a Velocidade saiu (parte D, D-1): a esteira ("Treadmill") compra o próximo tier, guardado em profile.Treadmill.Tier
local LEVELS = { House = true, Fence = true, Farm = true, Stamina = true }
-- os guardas da casa: o nível fica em profile.Guards
local GUARDS = { Dog = true, Guard = true }

-- quantos desse item de fuga o jogador tem (o skate: 0 ou 1). Save antigo, sem o campo, conta como 0
function PurchaseRules.EscapeCount(profile, id: string): number
	local own = type(profile.Escape) == "table" and profile.Escape[id]
	return if own == true then 1 elseif type(own) == "number" then own else 0
end

-- quantas entregas o perfil já fez (o save guarda em Stats; o State manda em Delivered)
local function delivered(profile): number
	local stats = type(profile.Stats) == "table" and profile.Stats.Delivered
	return tonumber(stats) or tonumber(profile.Delivered) or 0
end

-- devolve (ok, custo, motivo)
function PurchaseRules.Validate(profile, kind: string, id: string?)
	local money, parts = 0, 0
	if kind == "Level" then
		local cost = Formulas.UpgradeCost(kind, LevelRules.Level(profile) + 1)
		if cost == nil then
			return false, nil, "MAX_LEVEL"
		end
		money = cost
	elseif LEVELS[kind] then
		local cost = Formulas.UpgradeCost(kind, (profile[kind] or 0) + 1)
		if cost == nil then
			return false, nil, "MAX_LEVEL"
		end
		money = cost
	elseif kind == "Treadmill" then
		local cost = Formulas.UpgradeCost(kind, TreadmillRules.TierOf(profile) + 1)
		if cost == nil then
			return false, nil, "MAX_LEVEL"
		end
		money = cost
	elseif GUARDS[kind] then
		if not Config.HomeGuards.On then
			return false, nil, "NOT_FOR_SALE"
		end
		local cost = HomeGuardRules.Price(kind, HomeGuardRules.Clean(profile.Guards)[kind] + 1)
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
	elseif kind == "Escape" then
		-- só os da lista: Config.Escape tem outras tabelas (Hide, Sewer...) que não são de vender
		if id == nil or not table.find(Config.Escape.Order, id) then
			return false, nil, "NOT_FOR_SALE"
		end
		local def = Config.Escape[id]
		if PurchaseRules.EscapeCount(profile, id) >= (def.Max or 1) then
			return false, nil, if def.Max then "ESCAPE_MAX" else "ESCAPE_OWNED"
		end
		money = def.Price
	elseif kind == "MintLook" then
		-- o visual da máquina de dinheiro: de graça, só os que já abriu ("0" = o do nível)
		local stage = tonumber(id)
		if stage == nil or (stage ~= 0 and Config.PlotLook.Mint.Stages[stage] == nil) then
			return false, nil, "NOT_FOR_SALE"
		elseif stage ~= 0 and not MintLook.Unlocked(stage, profile.Farm or 1, delivered(profile)) then
			return false, nil, "MINT_LOCKED"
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
	if kind == "Level" then
		profile.Farm = LevelRules.Level(profile) + 1
		profile.MintLook = 0 -- a máquina nova aparece na hora (o visual dá para escolher de novo)
		LevelRules.Raise(profile)
	elseif LEVELS[kind] then
		profile[kind] = (profile[kind] or 0) + 1
		if kind == "Farm" then
			profile.MintLook = 0 -- melhorou: a máquina nova aparece na hora (o visual dá para escolher de novo)
		end
	elseif kind == "Treadmill" then
		local tier = TreadmillRules.TierOf(profile) + 1
		if type(profile.Treadmill) ~= "table" then
			profile.Treadmill = { Tier = 1, Level = 0, Bar = 0 }
		end
		profile.Treadmill.Tier = tier
	elseif GUARDS[kind] then
		local guards = HomeGuardRules.Clean(profile.Guards)
		guards[kind] += 1
		profile.Guards = guards
	elseif kind == "MintLook" then
		profile.MintLook = tonumber(id)
	elseif kind == "Piston" then
		profile.Pistons[id :: string] = (profile.Pistons[id :: string] or 0) + 1
	elseif kind == "Decoder" then
		profile.Decoders[id :: string] = (profile.Decoders[id :: string] or 0) + 1
	elseif kind == "Weapon" then
		profile.Weapons[id :: string] = 1
		profile.Blueprints[id :: string] = nil
	elseif kind == "Escape" then
		if type(profile.Escape) ~= "table" then
			profile.Escape = { Smoke = 0, Banana = 0, Skate = false }
		end
		local have = PurchaseRules.EscapeCount(profile, id :: string)
		profile.Escape[id :: string] = if Config.Escape[id :: string].Max then have + 1 else true
	else
		profile.Weapons[id :: string] += 1
	end
	return true, nil
end

return PurchaseRules
