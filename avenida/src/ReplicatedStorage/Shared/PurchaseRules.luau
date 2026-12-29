-- Regras de compra (GDD 5, 9). Puro: sem serviços do Roblox. `profile` é a tabela do save.
local Config = require(script.Parent.Config)
local Formulas = require(script.Parent.Formulas)
local HomeGuardRules = require(script.Parent.HomeGuardRules)
local LevelRules = require(script.Parent.LevelRules)
local MintLook = require(script.Parent.MintLook)

local PurchaseRules = {}

-- a base sobe inteira por um nível só ("Level", Shared/LevelRules): casa, cercado, máquina e esteira não se compram mais uma por uma
local LEVELS = { Stamina = true }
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

-- quanto custa agora, para esta pessoa, o que tem preço de loja: "Piston", "Decoder", "Escape", "Dog", "Guard" (o nível seguinte dele) e "Stamina" (o seguinte). O
-- preço acompanha a base dela (LevelRules.Price). As telas mostram este, e é este que o servidor cobra; nil = não se compra
function PurchaseRules.Price(profile, kind: string, id: string?): number?
	local base = LevelRules.Level(profile)
	if LEVELS[kind] then
		return Formulas.UpgradeCost(kind, (profile[kind] or 0) + 1, base)
	elseif GUARDS[kind] then
		return HomeGuardRules.Price(kind, HomeGuardRules.Clean(profile.Guards)[kind] + 1, base)
	end
	local list: any = if kind == "Piston" then Config.Pistons elseif kind == "Decoder" then Config.Decoders elseif kind == "Escape" then Config.Escape else nil
	local def = if list and id then list[id] else nil
	return if type(def) == "table" and def.Price then LevelRules.Price(def.Price, base) else nil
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
		local cost = PurchaseRules.Price(profile, kind)
		if cost == nil then
			return false, nil, "MAX_LEVEL"
		end
		money = cost
	elseif GUARDS[kind] then
		if not Config.HomeGuards.On then
			return false, nil, "NOT_FOR_SALE"
		end
		local cost = PurchaseRules.Price(profile, kind)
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
		end
		local cost = PurchaseRules.Price(profile, kind, id)
		if cost == nil then
			return false, nil, "NOT_FOR_SALE"
		end
		money = cost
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
			if owned >= Formulas.TopStar() then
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
		money = PurchaseRules.Price(profile, kind, id) :: number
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

-- sobe a base um nível, sem cobrar; devolve o nível novo
function PurchaseRules.Grant(profile): number
	profile.Farm = LevelRules.Level(profile) + 1
	profile.MintLook = 0 -- a máquina nova aparece na hora (o visual dá para escolher de novo)
	LevelRules.Raise(profile)
	return profile.Farm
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
		PurchaseRules.Grant(profile)
	elseif LEVELS[kind] then
		profile[kind] = (profile[kind] or 0) + 1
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
