--!strict
--[[
	CheerRules (ModuleScript em ReplicatedStorage.Shared): qual comemoração cada entrega ganha (StarterPlayerScripts/Cheer). Lógica pura, testada no Lune.
	  CheerRules.Tier(amount, rarity, C)  o número da festa (1 a #C.Tiers): a do dinheiro ou a do item raro, a maior. C = Config.Cheer
]]

local CheerRules = {}

function CheerRules.Tier(amount: any, rarity: any, C: any): number
	local best = 1
	if type(amount) == "number" and amount == amount then
		for i, tier in C.Tiers do
			if amount >= tier.From then
				best = i
			end
		end
	end
	local item = if type(rarity) == "string" then C.Rarity[rarity] else nil
	return math.clamp(math.max(best, item or 1), 1, #C.Tiers)
end

return CheerRules
