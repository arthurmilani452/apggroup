-- Clima de cada zona (Task 30): o mapa zona -> efeito do Shared/WeatherRules, o Config.Weather (a taxa, a cor e o tamanho por zona;
-- metade da taxa com "gráficos baixos") e a fiação (Weather no ClientMain, num pcall como os outros do mundo na tela).
return function(t)
	local R = t.require("ReplicatedStorage/Shared/WeatherRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local W = Config.Weather

	-- a tabela é pelo NOME da zona: um nome que não existe no Config.Zones (digitado errado ou zona que mudou de nome) não passa
	local byName = {}
	for n, zone in Config.Zones do
		byName[zone.Name] = n
	end
	for name in W.Zones do
		t.check(byName[name] ~= nil, "Config.Weather.Zones." .. name .. " não é uma zona do Config.Zones")
	end

	-- o brief: folhas (Bairro e Bairro Nobre), poeira (Deserto), neve (Montanha), cinzas (Vulcão)
	local expect = {
		Bairro = "Folhas",
		["Bairro Nobre"] = "Folhas",
		Deserto = "Poeira",
		["Montanha Nevada"] = "Neve",
		Vulcao = "Cinzas",
	}
	for name, kind in expect do
		local fx = R.For(Config, byName[name])
		t.check(fx ~= nil, name .. " tem clima")
		if fx then
			t.eq(fx.Kind, kind, "o clima do " .. name)
		end
	end

	-- nada na praça (zona 0), na Praia, na Cidade Neon e no Centro Financeiro; nem em zona que não existe
	t.eq(R.For(Config, 0), nil, "a praça fica sem clima")
	t.eq(R.For(Config, byName["Praia"]), nil, "a Praia fica sem clima")
	t.eq(R.For(Config, byName["Cidade Neon"]), nil, "a Cidade Neon fica sem clima")
	t.eq(R.For(Config, byName["Centro Financeiro"]), nil, "o Centro Financeiro fica sem clima")
	t.eq(R.For(Config, 99), nil, "zona que não existe")
	t.eq(R.For(Config, -1), nil, "ainda sem zona")

	-- os números de cada efeito
	local count = 0
	for name, fx in W.Zones do
		count += 1
		t.check(fx.Rate > 0 and fx.Rate <= 200, name .. ": a taxa")
		t.check(fx.Size[1] > 0 and fx.Size[1] <= fx.Size[2], name .. ": o tamanho (de, até)")
		t.check(fx.Life[1] > 0 and fx.Life[1] <= fx.Life[2], name .. ": a vida (de, até)")
		t.check(fx.Speed[1] <= fx.Speed[2], name .. ": a velocidade (de, até)")
		for i = 1, 3 do
			t.check(fx.Color[i] >= 0 and fx.Color[i] <= 255, name .. ": a cor em 0 a 255")
		end
		t.check(fx.Drop >= 0 and fx.Drop <= W.Box[2], name .. ": a altura da nuvem de partículas")
	end
	t.eq(count, 5, "cinco zonas com clima")
	t.check(W.Box[1] >= 40 and W.Box[3] >= 40 and W.Box[2] > 0, "a caixa em volta da câmera")

	-- "gráficos baixos": metade da taxa
	t.eq(W.LowGfx, 0.5, "metade com gráficos baixos")
	local fx = R.For(Config, byName["Montanha Nevada"])
	t.check(fx ~= nil and R.Rate(Config, fx, false) == fx.Rate, "taxa inteira")
	t.check(fx ~= nil and R.Rate(Config, fx, true) == fx.Rate * 0.5, "metade da taxa")
	t.eq(R.Rate(Config, nil, false), 0, "sem efeito, taxa 0")

	-- a imagem: a do AssetIds quando existe (folha e floco), a do Roblox quando não
	local ids = t.require("ReplicatedStorage/Shared/AssetIds")
	t.check(ids.clima_folha ~= nil and ids.clima_floco ~= nil, "as imagens do clima foram enviadas")
	t.eq(R.Texture({ clima_folha = "rbxassetid://1" }, "Folhas"), "rbxassetid://1", "as folhas usam a imagem do AssetIds")
	t.eq(R.Texture({ clima_floco = "rbxassetid://2" }, "Neve"), "rbxassetid://2", "a neve usa a imagem do AssetIds")
	t.eq(R.Texture(ids, "Folhas"), ids.clima_folha, "as folhas do jogo usam a folha")
	t.check(R.Texture({}, "Folhas"):find("rbxasset://", 1, true) == 1, "sem o ID, as folhas caem na imagem do Roblox")
	t.check(R.Texture({}, "Poeira"):find("smoke_main", 1, true) ~= nil, "a poeira usa a fumaça do Roblox")
	t.check(R.Texture({}, "Inventado"):find("rbxasset://", 1, true) == 1, "clima desconhecido cai numa imagem do Roblox")

	-- a fiação: o ClientMain liga o Weather num pcall, como o Pedestrians
	local client = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	t.check(client:find('local weatherLoaded, Weather = pcall(function()', 1, true) ~= nil, "o Weather carrega num pcall")
	t.check(client:find("Weather = Weather.Start,", 1, true) ~= nil, "o Weather liga com os outros do mundo na tela")
end
