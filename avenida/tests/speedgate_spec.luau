-- A VELOCIDADE MÍNIMA para roubar (Shared/SpeedGate): a tabela que o dono aprovou em 29/12, o tempo do roubo, a polícia, as telas e o servidor
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Gate = t.require("ReplicatedStorage/Shared/SpeedGate")
	local HeistBook = t.require("ReplicatedStorage/Shared/HeistBook")
	local More = t.require("ReplicatedStorage/Shared/NextMore")
	local ShopBook = t.require("ReplicatedStorage/Shared/ShopBook")
	local G = Config.SpeedGate

	local function save(level: number, farm: number?): any
		return { Treadmill = { Tier = 1, Level = level, Bar = 0 }, Farm = farm or 1 }
	end

	-- o que cada zona pede
	t.eq(table.concat(G.Min, " "), "0 90 120 145 170 200", "a tabela aprovada")
	t.check(#G.Min >= Config.Map.ActiveZones, "toda zona aberta tem a sua")
	for _, heist in HeistBook.All() do
		t.eq(Gate.Need(heist.Id), G.Min[ShopBook.Any(heist.Id).Zone], heist.Id .. " pede o da zona dela")
	end
	t.eq(Gate.Need("NaoExiste"), 0, "lugar desconhecido não prende ninguém")
	t.eq(Gate.Need(Config.Tutorial.TargetShop), 0, "a loja do tutorial é livre")

	-- o número é o da tela: 80 no começo, +2 por nível de esteira; depois do nível 10 da base ele cresce com ela
	t.eq(Gate.Kmh(save(0)), 80, "quem começa")
	t.eq(Gate.Kmh(save(20)), 120, "nível 20 da esteira")
	t.eq(Gate.Kmh(nil), 80, "o save ainda não chegou")
	t.check(Gate.Kmh(save(0, 30)) > 1e5, "a base do nível 30 corre a mais de cem mil na tela")
	t.eq(Gate.Legs(save(0, 30)), 27, "e as pernas de verdade só ganham 3 studs/s")

	-- os degraus
	for zone, level in { [2] = 5, [3] = 20, [4] = 33, [5] = 45, [6] = 60 } do
		local id = ""
		for _, heist in HeistBook.All() do
			if ShopBook.Any(heist.Id).Zone == zone then
				id = heist.Id
			end
		end
		t.check(id ~= "", "a zona " .. zone .. " tem o que roubar")
		t.check(Gate.May(id, Gate.Kmh(save(level))) and not Gate.May(id, Gate.Kmh(save(level - 1))), "zona " .. zone .. ": abre no nível " .. level .. " da esteira")
		t.eq(Gate.Times(id, G.Min[zone]), 1, "no mínimo, o tempo de sempre")
		t.eq(Gate.Times(id, G.Min[zone] + 9), 1, "9 km/h a mais ainda não muda")
		t.eq(Gate.Times(id, G.Min[zone] + 10), 0.95, "10 km/h a mais: 5% mais rápido")
		t.eq(Gate.Times(id, G.Min[zone] + 100), 0.5, "100 a mais: a metade")
		t.eq(Gate.Times(id, 1e12), 0.5, "nunca menos que a metade")
	end
	t.eq(Gate.Times("Pastelaria", 1e12), 1, "na primeira zona o tempo é igual para todos")

	-- a polícia: a cada stud/s acima do mínimo, meio a mais (10 km/h dela -> 5 dele)
	for zone = 2, 6 do
		local base, least = Config.Police.Speed[zone], G.Min[zone] / Config.Treadmill.Kmh
		t.eq(Gate.Chase(zone, nil), base, "sem saber de quem, a de sempre")
		t.eq(Gate.Chase(zone, 10), base, "quem corre pouco não a deixa mais lenta")
		t.check(math.abs(Gate.Chase(zone, least + 6) - base - 3) < 1e-9, "zona " .. zone .. ": 20 km/h a mais, ela ganha 10")
	end
	t.eq(Gate.Chase(1, 60), nil, "a primeira zona não tem polícia")

	-- a sugestão: a arma e as pernas
	local best = { Soco = 1, Pistola = 1 }
	local function pick(kmh: number?): number
		return (HeistBook.Pick(best, function() return true end, kmh) :: any).Danger
	end
	for zone = 1, 5 do -- (na 6 os golpes que pagam mais por pessoa ainda são os da 5)
		t.eq(pick(G.Min[zone]), zone, "com " .. G.Min[zone] .. " km/h a sugestão é da zona " .. zone)
	end
	t.eq(pick(nil), 5, "sem a velocidade, só a arma conta")

	-- a linha do próximo prêmio: a zona seguinte e quanto falta
	local one: any = More.Speed(save(0))
	t.eq(one.Id .. " " .. one.N .. " " .. one.Have .. "/" .. one.Need, "Speed2 10 0/10", "quem começa: faltam 10 para a praia")
	t.check(math.abs(one.Seconds - Config.NextPrize.Home - 190) < 2, "uns três minutos de esteira (" .. one.Seconds .. ")")
	one = More.Speed(save(12))
	t.eq(one.Id .. " " .. one.N .. " " .. one.Have .. "/" .. one.Need, "Speed3 16 14/30", "no meio do caminho do deserto")
	t.eq(More.Speed(save(60)), nil, "quem corre o que a última pede não vê mais")
	t.eq(More.Speed({}), nil, "sem a esteira no State, nada")

	-- quem segura: o tempo dela vem do servidor; sem ele, o do botão desta tela
	local function thing(own: number?, parent: any?): any
		return { Parent = parent, GetAttribute = function(_, name) return if name == "HeldFor" then own else nil end }
	end
	t.eq(Gate.Hold({ Parent = thing(6), HoldDuration = 0 }), 6, "o caixa diz")
	t.eq(Gate.Hold({ Parent = thing(nil, thing(2.5)), HoldDuration = 5 }), 2.5, "na vitrine quem diz é o item")
	t.eq(Gate.Hold({ Parent = thing(nil), HoldDuration = 5 }), 5, "ninguém disse: o do botão")

	-- a cena da loja nova: quem acabou de comprar o Chinelo ainda corre pouco para a praia, e a legenda diz quanto falta
	local scene = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/Cutscenes.luau")
	t.check(string.find(scene, 'if slow then "CUT_UNLOCKED_RUN" else "CUT_UNLOCKED"', 1, true) ~= nil, "a legenda muda com as pernas dele")
	t.check(not Gate.May("Quiosque", Gate.Kmh({ Farm = 2, Treadmill = { Tier = 1, Level = 0, Bar = 0 } })), "é o caso de quem acaba a lição")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	for _, lang in { "pt", "en" } do
		local text = Strings[lang].CUT_UNLOCKED_RUN:gsub("{need}", tostring(Gate.Need("Quiosque"))):gsub("{name}", Strings[lang].SHOP_Quiosque)
		t.check(utf8.len(text) <= 52, "cabe numa linha: " .. text)
	end

	-- quem acabou de nascer: as mesmas pernas, com as da base, e a polícia já as conhece (sem esperar ele entrar numa loja)
	local main = t.readFile("avenida/src/ServerScriptService/Main.server.luau")
	t.check(string.find(main, "local legs = SpeedGate.Legs(data)", 1, true) and string.find(main, 'character:SetAttribute("Legs", legs)', 1, true), "o Main põe as pernas no corpo novo")
	t.eq(Gate.Legs({}), Config.Treadmill.Base, "o save que ainda não chegou vale o começo")
	---------------------------------------------------------------- o botão de quem corre pouco: a conta é a das pernas, e com o turbo do começo ligado ele diz isso (a tela mostra 147)
	local w = require("@lune/luau").load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()(t.readFile, { lang = "pt" })
	local host = w.make("Part", w.space)
	local prompt = w.make("ProximityPrompt", host)
	for name, value in { For = "All", ActionKey = "PROMPT_ROB", ObjectKey = "SHOP_Quiosque", Gate = "Quiosque", Hold = 4 } do
		prompt:SetAttribute(name, value)
	end
	prompt.HoldDuration, prompt.Enabled, prompt.AttributeChanged = 4, true, { Connect = function() return {} end }
	local body = w.make("Model", w.space)
	body:SetAttribute("Legs", 24)
	body:SetAttribute("BaseWalkSpeed", Config.Start.Speed)
	w.services.Players.LocalPlayer.Character = body
	local Filter = w.client("PromptFilter")
	Filter.Start()
	local function told(level: number): string
		Filter.SetSnapshot({ Farm = 1, Treadmill = { Tier = 1, Level = level, Bar = 0 } })
		return prompt.ActionText .. " | " .. prompt.ObjectText .. " | " .. prompt.HoldDuration
	end
	t.eq(told(0), "Precisa de 90 km/h | Só com as pernas: 80 km/h | 0", "com o turbo")
	body:SetAttribute("BaseWalkSpeed", 24)
	t.eq(told(0), "Precisa de 90 km/h | Você corre a 80 km/h | 0", "sem ele")
	t.eq(told(5), "Assaltar | Quiosque | 4", "treinou: o botão de sempre")
	t.eq(table.concat(w.warns, " "), "", "nenhum erro")
end
