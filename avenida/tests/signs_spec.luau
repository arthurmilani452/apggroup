--[[
	SignRules (puro): os nomes em letras 3D das placas (art/blender/Letras3D.py) têm uma malha por idioma, com o rótulo terminado em Pt ou En;
	a tela de cada pessoa (WorldSigns, localizeMesh) mostra só a do idioma dela. Peça sem idioma no rótulo é de todo mundo: não mexe.
]]
return function(t)
	local Signs = t.require("ReplicatedStorage/Shared/SignRules")

	for name, language in { NomePt_FFC83D = "pt", NomeEn_FFC83D = "en", PiscaPt_2EE6D6_Neon = "pt", PiscaEn_2EE6D6_Neon = "en" } do
		t.eq(Signs.Language(name), language, name)
		t.eq(Signs.Transparency(name, language), 0, name .. ": aparece para quem lê nesse idioma")
		t.eq(Signs.Transparency(name, if language == "pt" then "en" else "pt"), 1, name .. ": some para quem lê no outro")
	end

	for _, name in { "Pivot", "Madeira_C48C54", "Pt", "En", "Hitbox", "Moldura_FFFFFF_Neon", "NomePt", "Nome_FFC83D" } do
		t.eq(Signs.Language(name), nil, name)
		t.eq(Signs.Transparency(name, "pt"), nil, name)
	end

	-- só os nomes de propósito podem acabar em Pt ou En: nenhuma outra peça dos modelos some da tela de alguém
	local pairsOf: { [string]: { pt: boolean?, en: boolean? } } = {}
	local serde = require("@lune/serde")
	for _, row in serde.decode("json", t.readFile("avenida/art/blender/out/models.json")) do
		for _, part in row.parts do
			local language = Signs.Language(part)
			if language then
				local label = string.sub(string.match(part, "^[^_]+") :: string, 1, -3)
				local key = row.name .. "/" .. label
				pairsOf[key] = pairsOf[key] or {}
				pairsOf[key][language] = true
			end
		end
	end
	for key, has in pairsOf do
		t.check(has.pt and has.en, key .. ": tem o nome num idioma só")
	end
end
