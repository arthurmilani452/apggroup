--!strict
--[[
	PoliceDress (ModuleScript em ReplicatedStorage > Shared): a farda da tropa nova (Config.TroopLook): a patente de cada zona, o que aparece em cada uma, as cores
	que mudam e o que acende quando ele vê o ladrão. Lógica pura, testada no Lune (tests/policedress_spec). Usam o servidor (PoliceBody, que monta) e a tela
	(CopLights, que acende). Nada daqui muda vida, velocidade ou dano: é só a roupa.
	  • PoliceDress.Rank(config, zone)   -> "Rua", "Tropa" ou "Elite"
	  • PoliceDress.Person(config, id)   -> (a ficha da pessoa na tropa nova, o número dela)?
	  • PoliceDress.Shown(look, label, rank)   a peça aparece nesta patente? (o fim do rótulo diz: Ranks.Shown)
	  • PoliceDress.Wearing(look, person, rank, labels)   -> a ficha pronta para montar nesta patente: as cores do corpo e, em Skip, os rótulos que ficam de fora
	  • PoliceDress.Paint(look, person, rank, label, hex)   -> a cor da peça nesta patente, ou nil (a do modelo). hex = a cor do modelo, "2C74FF"; o rótulo ganha dela
	  • PoliceDress.Lamp(label)   -> o que a peça acende: "Eye", "Iris", "Glass", "Red", "Blue", ou nil
	  • PoliceDress.Glow(look, rank, lamp, on, beat)   -> a cor acesa, ou nil (apagada). beat = a batida da sirene (0 vermelha, 1 azul; nil = as duas, parado)
]]

local PoliceDress = {}

function PoliceDress.Rank(config: any, zone: number?): string
	local list = config.TroopLook.Ranks.Zones
	return list[math.clamp(zone or 1, 1, #list)]
end

function PoliceDress.Person(config: any, id: any): (any?, number?)
	for k, person in config.TroopLook.People do
		if person.Id == id then
			return person, k
		end
	end
	return nil, nil
end

function PoliceDress.Shown(look: any, label: string, rank: string): boolean
	for ending, ranks in look.Ranks.Shown do
		if string.sub(label, -#ending) == ending then
			return table.find(ranks, rank) ~= nil
		end
	end
	return true
end

-- o que muda nesta patente: o de todos (look.Dress) e, por cima, o que é só da pessoa (person.Dress)
local function change(look: any, person: any, rank: string, part: string, key: string): { number }?
	local own = person.Dress and person.Dress[rank] and person.Dress[rank][part]
	local all = look.Dress and look.Dress[rank] and look.Dress[rank][part]
	return (own and own[key]) or (all and all[key]) or nil
end

function PoliceDress.Wearing(look: any, person: any, rank: string, labels: { string }): any
	local out = table.clone(person)
	out.Colors, out.Skip = {}, {}
	for key, color in person.Colors do
		out.Colors[key] = change(look, person, rank, "Body", key) or color
	end
	for _, label in labels do
		if not PoliceDress.Shown(look, label, rank) then
			table.insert(out.Skip, label)
		end
	end
	return out
end

function PoliceDress.Paint(look: any, person: any, rank: string, label: string, hex: string): { number }?
	return change(look, person, rank, "Gear", label) or change(look, person, rank, "Gear", string.upper(hex))
end

function PoliceDress.Lamp(label: string): string?
	if label == "HeadOlho" then
		return "Eye"
	elseif label == "HeadIris" then
		return "Iris"
	elseif string.find(label, "Viseira", 1, true) or string.find(label, "Luz", 1, true) then
		return "Glass"
	elseif string.find(label, "Sirene", 1, true) then
		return "Red"
	end
	return if string.find(label, "Giro", 1, true) then "Blue" else nil
end

function PoliceDress.Glow(look: any, rank: string, lamp: string, on: boolean, beat: number?): { number }?
	if not on or (lamp == "Red" and beat == 1) or (lamp == "Blue" and beat == 0) then
		return nil
	end
	local glow = look.Glow
	return (glow[rank] and glow[rank][lamp]) or glow.All[lamp]
end

return PoliceDress
