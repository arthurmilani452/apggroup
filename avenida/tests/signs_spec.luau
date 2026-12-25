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

	-- o prédio com a letra antiga só em português: a âncora do nome em inglês diz qual letra some (Covers: o Model irmão e os rótulos)
	t.eq(Signs.Label("Letra_FFC83D_Neon"), "Letra", "o rótulo da peça")
	t.eq(Signs.Label("Pivot"), nil, "a Pivot não tem rótulo")
	local sibling, labels = Signs.Covers("Fachada:Letra,Coco")
	t.eq(sibling, "Fachada", "o Model irmão")
	t.check(labels ~= nil and labels.Letra and labels.Coco and not labels.Fachada, "os rótulos da letra antiga")
	for _, wrong in { "", "Fachada", "Fachada:", ":Letra", 3, true } do
		t.eq(Signs.Covers(wrong), nil, tostring(wrong) .. ": não esconde nada")
	end
	t.eq(Signs.Covers(nil), nil, "sem o atributo, não esconde nada")

	-- só os nomes de propósito podem acabar em Pt ou En: nenhuma outra peça dos modelos some da tela de alguém. O modelo que é só do inglês
	-- (o nome dele acaba em En: art/blender/NomesIngles.py e CasasIngles.py) é o contrário: não tem peça que apareça para os outros
	local pairsOf: { [string]: { pt: boolean?, en: boolean? } } = {}
	local serde = require("@lune/serde")
	for _, row in serde.decode("json", t.readFile("avenida/art/blender/out/models.json")) do
		local english = string.sub(row.name, -2) == "En"
		for _, part in row.parts do
			local language = Signs.Language(part)
			if english then
				t.check(part == "Pivot" or string.match(part, "^[%a%d_]-En_%x%x%x%x%x%x") ~= nil, row.name .. "/" .. part .. ": peça sem o En no modelo do inglês")
			elseif language then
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
