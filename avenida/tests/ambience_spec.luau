-- Som de fundo de cada lugar (Task 23): o mapa zona -> som do Shared/AmbienceRules (Config.Ambience, as chaves som_<nome> do
-- Shared/AssetIds), o volume com o botão "Som de fundo" dos Ajustes (atributo AmbienceOff), o Boing do trampolim e a fiação
-- (Ambience no ClientMain, num pcall como os outros do mundo na tela).
return function(t)
	local R = t.require("ReplicatedStorage/Shared/AmbienceRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local ids = t.require("ReplicatedStorage/Shared/AssetIds")
	local A = Config.Ambience

	-- os números do brief
	t.eq(A.Volume, 0.35, "o volume do som de fundo")
	t.eq(A.Fade, 2, "a troca de um som para o outro (s)")

	-- a tabela é pelo NÚMERO da zona (o ZoneLight.Current(): 0 = praça e a ordem do Config.Zones): cada número cai na zona certa
	local expect = {
		[0] = "som_praca",
		Bairro = "som_bairro",
		Praia = "som_praia",
		Deserto = "som_deserto",
		["Cidade Neon"] = "som_neon",
		["Bairro Nobre"] = "som_nobre",
		["Centro Financeiro"] = "som_bairro", -- a rua de cidade, com a buzina de longe
	}
	t.eq(R.Key(Config, 0), "som_praca", "a praça (zona 0) toca o chafariz")
	t.eq(R.Key(Config, 0, false), "som_praca", "sem o Natal, o chafariz")
	t.eq(R.Key(Config, 0, true), "som_bairro", "no Natal a árvore está no lugar do chafariz: a praça toca o som do Bairro")
	for zone = 1, #Config.Zones do
		t.eq(R.Key(Config, zone, true), R.Key(Config, zone), "no Natal as zonas tocam o de sempre: " .. zone)
	end
	t.eq(R.SoundId(Config, t.require("ReplicatedStorage/Shared/AssetIds"), 0, true), t.require("ReplicatedStorage/Shared/AssetIds").som_bairro, "e o som tem ID")
	local withSound = 0
	for n, zone in Config.Zones do
		local want = expect[zone.Name]
		t.eq(R.Key(Config, n), want, "o som da zona " .. n .. " (" .. zone.Name .. ")")
		if want then
			withSound += 1
		end
	end
	t.eq(withSound, Config.Map.ActiveZones, "toda zona aberta com som (e a praça)")
	-- as zonas em obra (Montanha Nevada, Vulcão) ficam em silêncio, e zona que não existe também
	t.eq(R.Key(Config, 7), nil, "a Montanha Nevada fica em silêncio")
	t.eq(R.Key(Config, 99), nil, "zona que não existe")
	t.eq(R.Key(Config, -1), nil, "ainda sem zona")

	-- o ID: o do AssetIds; sem ID (ainda não enviado) ou sem som = "" (silêncio)
	local fake = { som_praca = "rbxassetid://10", som_neon = "rbxassetid://40" }
	t.eq(R.SoundId(Config, fake, 0), "rbxassetid://10", "a praça usa o ID do AssetIds")
	t.eq(R.SoundId(Config, fake, 4), "rbxassetid://40", "a Cidade Neon usa o ID do AssetIds")
	t.eq(R.SoundId(Config, fake, 1), "", "sem o ID no AssetIds, silêncio")
	t.eq(R.SoundId(Config, fake, 7), "", "zona sem som, silêncio")
	t.eq(R.SoundId(Config, {}, 0), "", "sem nenhum ID, silêncio")

	-- os 6 sons foram enviados ao grupo (tools/roblox_assets.py --kind audio) e o jogo usa esses IDs
	for zone = 0, Config.Map.ActiveZones do
		local key = A.Zones[zone]
		local id = ids[key]
		t.check(type(id) == "string" and id:match("^rbxassetid://%d+$") ~= nil, key .. " tem ID no AssetIds")
		t.eq(R.SoundId(Config, ids, zone), id, "a zona " .. zone .. " toca o " .. key)
	end

	-- o botão "Som de fundo" (atributo AmbienceOff do jogador): desligado = volume 0; ligado (o padrão) = Config.Ambience.Volume
	t.eq(R.Volume(Config, false), 0.35, "ligado: o volume do Config")
	t.eq(R.Volume(Config, true), 0, "desligado: mudo")

	-- o Boing do trampolim (Task 14 deixou vazio) é o som_boing enviado junto
	t.check(type(ids.som_boing) == "string" and ids.som_boing:match("^rbxassetid://%d+$") ~= nil, "o boing tem ID no AssetIds")
	t.eq(Config.Sounds.Boing, ids.som_boing, "Config.Sounds.Boing é o som_boing")

	-- a fiação: o ClientMain liga o Ambience num pcall (com um substituto vazio), com os outros do mundo na tela
	local client = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	t.check(client:find("local ambienceLoaded, Ambience = pcall(function()", 1, true) ~= nil, "o Ambience carrega num pcall")
	t.check(client:find("Ambience = { Start = function() end }", 1, true) ~= nil, "sem o módulo, um substituto vazio")
	t.check(client:find("Ambience = Ambience.Start,", 1, true) ~= nil, "o Ambience liga com os outros do mundo na tela")

	-- o Ambience: dois Sound em laço, a zona pelo ZoneLight, as contas pelo AmbienceRules, o atributo do botão
	local amb = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/Ambience.luau")
	t.check(amb:find("Looped = true", 1, true) ~= nil, "os sons tocam em laço")
	t.check(amb:find("ZoneLight.Current()", 1, true) ~= nil, "a zona vem do ZoneLight")
	t.check(amb:find("AmbienceRules.SoundId(", 1, true) ~= nil and amb:find("AmbienceRules.Volume(", 1, true) ~= nil, "as contas são do AmbienceRules")
	t.check(amb:find('GetAttributeChangedSignal("AmbienceOff")', 1, true) ~= nil, "o botão muda o som na hora")
	t.check(amb:find("Config.Sounds", 1, true) == nil, "o som de fundo não mexe nos efeitos")

	-- o botão nos Ajustes: liga e desliga o atributo AmbienceOff, como o "Gráficos baixos" faz com o LowGfx
	local panel = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/SettingsPanel.luau")
	t.check(panel:find('player:SetAttribute("AmbienceOff", player:GetAttribute("AmbienceOff") ~= true)', 1, true) ~= nil, "o botão troca o AmbienceOff")
	t.check(panel:find('addRow(body, 2, "som", C.Purple, "SETTINGS_AMBIENCE", "SETTINGS_AMBIENCE_DESC"', 1, true) ~= nil, "a linha Som de fundo (2ª, embaixo dos gráficos)")
	t.check(panel:find('return player:GetAttribute("AmbienceOff") ~= true', 1, true) ~= nil, "ligado é o padrão (sem o atributo)")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	t.eq(Strings.pt.SETTINGS_AMBIENCE, "Som de fundo", "o rótulo em português")
	t.check(type(Strings.en.SETTINGS_AMBIENCE) == "string", "o rótulo em inglês")
	t.check(type(Strings.pt.SETTINGS_AMBIENCE_DESC) == "string" and type(Strings.en.SETTINGS_AMBIENCE_DESC) == "string", "a explicação nas duas línguas")
end
