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

	-- folhas (Bairro e Bairro Nobre), neve (Montanha) e cinzas (Vulcão)
	local expect = {
		Bairro = "Folhas",
		["Bairro Nobre"] = "Folhas",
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

	-- o Deserto ficou sem a poeira (pedido do dono): nada sopra lá, de dia nem de noite; no Natal neva como nos outros
	t.eq(R.For(Config, byName["Deserto"]), nil, "o Deserto não tem mais poeira no ar")
	t.eq(R.For(Config, byName["Deserto"], nil, true), nil, "nem de noite")
	t.check(R.Event(Config, true) ~= nil and R.For(Config, byName["Deserto"], R.Event(Config, true)) == R.Event(Config, true), "no Natal neva no Deserto também")
	for _, list in { W.Zones, W.Night } do
		for name, fx in list do
			t.check(fx.Kind ~= "Poeira", name .. ": poeira no ar")
		end
	end
	-- e o ar de lá é limpo e quente: menos névoa do que em qualquer outra zona (dá para ver até o fim da rua) e a cor puxando para o sol
	local desert = Config.Zones[byName["Deserto"]].Light
	for name, n in byName do
		t.check(name == "Deserto" or desert.Fog < Config.Zones[n].Light.Fog, "o Deserto tem menos névoa que " .. name)
	end
	t.check(desert.Tint[1] > desert.Tint[2] and desert.Tint[2] > desert.Tint[3], "a luz do Deserto é quente")

	-- nada na praça (zona 0), na Praia, na Cidade Neon e no Centro Financeiro; nem em zona que não existe
	t.eq(R.For(Config, 0), nil, "a praça fica sem clima")
	t.eq(R.For(Config, byName["Praia"]), nil, "a Praia fica sem clima")
	t.eq(R.For(Config, byName["Cidade Neon"]), nil, "a Cidade Neon fica sem clima")
	t.eq(R.For(Config, byName["Centro Financeiro"]), nil, "o Centro Financeiro fica sem clima")
	t.eq(R.For(Config, 99), nil, "zona que não existe")
	t.eq(R.For(Config, -1), nil, "ainda sem zona")

	-- de noite: os vagalumes no lugar das folhas do Bairro, e só lá; no Natal a neve ganha deles, e o resto fica como de dia
	local flies = R.For(Config, byName["Bairro"], nil, true)
	t.eq(flies, W.Night.Bairro, "de noite, vagalumes no Bairro")
	t.eq(R.For(Config, byName["Bairro"], nil, false), W.Zones.Bairro, "de dia, as folhas de volta")
	local snow = R.Event(Config, true)
	t.eq(R.For(Config, byName["Bairro"], snow, true), snow, "no Natal neva também de noite")
	t.eq(R.For(Config, 0, nil, true), nil, "a praça continua sem clima de noite")
	for name, n in byName do
		if name ~= "Bairro" then
			t.eq(R.For(Config, n, nil, true), R.For(Config, n), name .. ": de noite igual ao de dia")
			t.eq(W.Night[name], nil, name .. " não tem clima só da noite")
		end
	end
	t.check(flies.Rate > 0 and flies.Rate <= 6 and flies.Life[2] <= 8, "uns vagalumes, não um enxame")
	t.check(flies.Blink == true and flies.Floor - flies.Box[2] / 2 > 0 and flies.Floor + flies.Box[2] / 2 <= 10, "piscam e ficam perto do chão, sem entrar nele")
	t.check(R.Texture({}, flies.Kind):find("sparkles", 1, true) ~= nil, "o vagalume é o brilho do Roblox, sem imagem nova")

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
	t.eq(count, 4, "quatro zonas com clima")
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
	t.check(R.Texture({}, "Cinzas"):find("smoke_main", 1, true) ~= nil, "as cinzas usam a fumaça do Roblox")
	t.check(R.Texture({}, "Inventado"):find("rbxasset://", 1, true) == 1, "clima desconhecido cai numa imagem do Roblox")

	-- a fiação: o ClientMain liga o Weather num pcall, como o Pedestrians
	local client = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	t.check(client:find('local weatherLoaded, Weather = pcall(function()', 1, true) ~= nil, "o Weather carrega num pcall")
	t.check(client:find("Weather = Weather.Start,", 1, true) ~= nil, "o Weather liga com os outros do mundo na tela")
end
