-- Somente projeção do snapshot. PurchaseRules continua decidindo se pode comprar.
local Config = require(script.Parent.Config)
local Formulas = require(script.Parent.Formulas)
local PurchaseRules = require(script.Parent.PurchaseRules)
local View = {}

function View.Action(profile, category: string, id: string)
	local kind = category
	local price, parts = 0, 0
	local plan
	if category == "Weapon" then
		local weapon = Config.Weapons[id]
		local stars = profile.Weapons[id]
		if stars then
			kind = "Star"
			if stars < Config.Stars.MaxTest then
				price, parts = Formulas.StarCost(id, stars + 1)
			end
		else
			price = weapon.Price
			if weapon.Blueprint then
				plan = if profile.Blueprints[id] then "SHOP_PLAN_OK" else "SHOP_PLAN_HINT"
			end
		end
	else
		local defs = if category == "Piston" then Config.Pistons else Config.Decoders
		price = defs[id].Price or 0
	end

	local ok, _, reason = PurchaseRules.Validate(profile, kind, id)
	local key, missing = "SHOP_BUY", 0
	if ok then
		if kind == "Star" then
			key = "SHOP_RAISE"
		end
	elseif reason == "MAX_LEVEL" then
		key = "SHOP_LIMIT"
	elseif reason == "NO_MONEY" or (reason == "NEED_BLUEPRINT" and price > profile.Wallet) then
		-- Validate pede a Planta primeiro. A tela informa os dois requisitos juntos.
		key, missing = "SHOP_NO_FUNDS", price - profile.Wallet
	elseif reason == "NO_PARTS" then
		key, missing = "SHOP_SHORT_PARTS", parts - profile.Parts
	elseif reason == "NEED_BLUEPRINT" then
		key = "SHOP_NO_PLAN"
	else
		key = "SHOP_ONLY_HEIST"
	end
	return { Kind = kind, Enabled = ok, Key = key, Missing = missing, Money = price, Parts = parts, Plan = plan }
end

function View.Stats(profile, id: string, preview: boolean)
	local def = Config.Weapons[id]
	local stars = profile.Weapons[id] or 0
	local level = math.clamp(stars + (if preview then 1 else 0), 1, Config.Stars.MaxTest)
	return { Formulas.WeaponDamage(id, level), def.Range, def.Cooldown }
end

function View.Delta(index: number, current: number, nextValue: number): number
	return math.sign(nextValue - current) * (if index == 3 then -1 else 1)
end

return View
