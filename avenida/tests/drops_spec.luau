return function(t)
	local Rng = t.require("ReplicatedStorage/Shared/Rng")
	local Drops = t.require("ReplicatedStorage/Shared/Drops")
	local none = function() return { Weapons = {}, Blueprints = {} } end

	local r = Rng.new(1)
	local out = Drops.Roll("Posto", r, { Weapons = { Soco = 1 }, Blueprints = {} })
	t.eq(out.Parts, 2, "Peças ×2 sempre")
	t.check(out.Decoders ~= nil and out.Pistons ~= nil and out.Blueprints ~= nil, "as quatro chaves existem")

	-- frequências com semente fixa (faixas de ~2,6 a 3,3 sigma; o teste é determinístico)
	local N = 20000
	local comum, planta, parts = 0, 0, 0
	for _ = 1, N do
		local o = Drops.Roll("Posto", r, none())
		comum += o.Decoders.Comum or 0
		if o.Blueprints.PeDeCabra then planta += 1 end
		parts += o.Parts
	end
	t.check(math.abs(comum / N - 0.25) <= 0.008, "Comum no Posto ≈ 25%")
	t.check(math.abs(planta / N - 0.10) <= 0.006, "Planta do Pé de Cabra ≈ 10%")
	t.eq(parts, 2 * N, "Peças sempre caem")

	-- quem já tem a arma ou a Planta nunca recebe a Planta
	local seenWeapon, seenBp = 0, 0
	for _ = 1, N do
		if Drops.Roll("Posto", r, { Weapons = { PeDeCabra = 1 }, Blueprints = {} }).Blueprints.PeDeCabra then seenWeapon += 1 end
		if Drops.Roll("Posto", r, { Weapons = {}, Blueprints = { PeDeCabra = true } }).Blueprints.PeDeCabra then seenBp += 1 end
	end
	t.eq(seenWeapon, 0, "Planta de arma que já tem")
	t.eq(seenBp, 0, "Planta que já tem")

	-- Pastelaria nunca dá Peças; Joalheria dá Épico ≈ 3%
	local anyParts, epico = 0, 0
	for _ = 1, N do
		anyParts += Drops.Roll("Pastelaria", r, none()).Parts
		epico += Drops.Roll("Joalheria", r, none()).Decoders.Epico or 0
	end
	t.eq(anyParts, 0, "Pastelaria sem Peças")
	t.check(math.abs(epico / N - 0.03) <= 0.004, "Joalheria Épico ≈ 3%")

	-- pistão: Eletrônicos Aço ≈ 5%
	local aco = 0
	for _ = 1, N do aco += Drops.Roll("Eletronicos", r, none()).Pistons.Aco or 0 end
	t.check(math.abs(aco / N - 0.05) <= 0.005, "Eletrônicos Aço ≈ 5%")

	-- determinismo
	local a = Drops.Roll("Joalheria", Rng.new(7), none())
	local b = Drops.Roll("Joalheria", Rng.new(7), none())
	t.eq(a.Decoders.Raro, b.Decoders.Raro, "mesma semente, mesmo resultado")

	local ok = pcall(Drops.Roll, "Inexistente", r, none())
	t.check(not ok, "estabelecimento desconhecido dá erro")
end
