-- Sorteio de itens ao entregar o malote (GDD 7.1). Puro: sem serviços do Roblox.
-- Cada item "Pode cair" é sorteado sozinho, com a própria chance. Peças (Chance 1) sempre caem.
local Config = require(script.Parent.Config)

local Drops = {}

-- owned = { Weapons = {[id] = estrela}, Blueprints = {[id] = true} }
function Drops.Roll(shopId: string, rng, owned)
	local shop = Config.Shops[shopId] or Config.BigHeists[shopId] -- loja ou golpe grande (o Museu do Sol)
	if not shop then
		error(("Drops.Roll: estabelecimento desconhecido '%s'"):format(tostring(shopId)), 2)
	end
	local out = { Decoders = {}, Pistons = {}, Parts = 0, Blueprints = {} }
	for _, d in shop.Drops do
		if d.Kind == "Blueprint" and (owned.Weapons[d.Id] or owned.Blueprints[d.Id]) then
			continue
		end
		if not rng:Chance(d.Chance) then
			continue
		end
		if d.Kind == "Decoder" then
			out.Decoders[d.Id] = (out.Decoders[d.Id] or 0) + d.Count
		elseif d.Kind == "Piston" then
			out.Pistons[d.Id] = (out.Pistons[d.Id] or 0) + d.Count
		elseif d.Kind == "Parts" then
			out.Parts += d.Count
		elseif d.Kind == "Blueprint" then
			out.Blueprints[d.Id] = true
		end
	end
	return out
end

return Drops
