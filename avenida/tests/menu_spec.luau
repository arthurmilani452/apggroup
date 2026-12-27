-- Shared/MenuRules: os ladrilhos do MENU, o que espera a pessoa (a bolinha), a mochila e quando ele pode abrir
return function(t)
	local M = t.require("ReplicatedStorage/Shared/MenuRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local AssetIds = t.require("ReplicatedStorage/Shared/AssetIds")
	local STEPS = Config.Tutorial.Steps
	local LOOKS = Config.UI.Menu.Looks

	---------------------------------------------------------------- os doze ladrilhos: cada um com nome nas duas línguas, cor e desenho
	t.eq(#M.Tiles, 12, "seis por duas filas")
	t.eq(table.find(M.Tiles, "Store"), nil, "a LOJA tem o botão dela, do lado de fora")
	local seen = {}
	for _, name in M.Tiles do
		t.check(not seen[name], name .. " uma vez só")
		seen[name] = true
		for _, lang in { "pt", "en" } do
			local text = Strings[lang]["MENU_" .. name]
			t.check(type(text) == "string" and #text > 0 and utf8.len(text) <= 10, lang .. ": o nome de " .. name .. " cabe no ladrilho")
		end
		local look = LOOKS[name]
		t.check(look ~= nil and (look.Color ~= nil or Config.UI.Kit.Tones[look.Tone] ~= nil), name .. ": tem cor")
		t.check(string.sub(look.Icons[1], 1, 3) == "mi_", name .. ": o desenho novo vem primeiro")
		local old = false
		for i, icon in look.Icons do
			t.check(AssetIds[icon] ~= nil, name .. ": o desenho " .. icon .. " não existe no AssetIds")
			old = old or (i > 1 and AssetIds[icon] ~= "")
		end
		t.check(old, name .. ": enquanto o novo não chega, um que já está no jogo")
	end
	for name in LOOKS do
		t.check(seen[name], name .. ": tem cara, mas não é ladrilho")
	end

	---------------------------------------------------------------- onde fica cada um: cada um na linha dele; faltou algum, os outros da linha crescem
	local function without(...: string): { string }
		local list = table.clone(M.Tiles)
		for _, name in { ... } do
			table.remove(list, table.find(list, name) :: number)
		end
		return list
	end
	for _, q in { { M.Tiles, 6, 2 }, { M.Tiles, 3, 4 }, { without("Dispute", "Garage"), 6, 2 }, { without("Dispute", "Garage"), 3, 4 }, { without("Friends"), 6, 2 }, { { "Settings" }, 6, 1 } } do
		local names, cols, want = q[1], q[2], q[3]
		local cells, rows = M.Grid(names, cols)
		local where = #names .. " em " .. cols
		t.eq(rows, want, where .. ": as filas")
		t.eq(#cells, #names, where .. ": todos aparecem")
		local taken, count = {}, {}
		for _, cell in cells do
			local key = cell.Row .. "," .. cell.Col
			t.check(not taken[key] and cell.Col >= 1 and cell.Col <= cell.Of and cell.Of <= cols, where .. ": " .. cell.Name .. " no lugar dele")
			taken[key] = true
			count[cell.Row] = (count[cell.Row] or 0) + 1
		end
		for _, cell in cells do
			t.eq(count[cell.Row], cell.Of, where .. ": " .. cell.Name .. " sabe quantos são na fila")
		end
	end
	local five = M.Grid(without("Dispute", "Garage"), 6)
	t.check(five[1].Name == "Base" and five[1].Of == 5 and five[6].Name == "Gang" and five[6].Row == 2 and five[6].Of == 5, "sem a DISPUTA e a GARAGEM: duas filas de cinco, e ninguém muda de fila")
	t.eq(#M.Grid({}, 6), 0, "nenhum")

	---------------------------------------------------------------- o que espera a pessoa: a bolinha do ladrilho e a soma
	local state = {
		Tutorial = STEPS + 1, Night = { Money = 900 }, Album = { Took = {}, Wait = 2, Percent = 3 },
		Missions = { Kit = "ready", List = { { Goal = 3, Have = 3 }, { Goal = 5, Have = 9, Paid = false }, { Goal = 3, Have = 3, Paid = true }, { Goal = 10, Have = 4 } } },
	}
	local counts, total = M.Waiting(state, { Gifts = 2, Base = 1 })
	t.eq(counts.Missions, 3, "duas prontas e o kit; a paga e a que falta não contam")
	t.eq(counts.Base, 2, "o cofre da noite e a mala destrancada")
	t.eq(counts.Album, 2, "os prêmios das páginas fechadas")
	t.eq(counts.Gifts, 2, "os presentes")
	t.eq(total, 9, "a bolinha do MENU é a soma")
	local with, same = M.Waiting(state, { Gifts = 2, Base = 1, Store = 4 })
	t.check(with.Store == 4 and same == 9, "a LOJA conta na bolinha dela, não na do MENU")
	local sum = 0
	for name, count in with do
		sum += if name == "Store" then 0 else count
	end
	t.eq(sum, same, "a soma é o que se vê nos ladrilhos")
	local none, zero = M.Waiting({ Tutorial = STEPS + 1 }, nil)
	t.check(next(none) == nil and zero == 0, "nada esperando, nada de bolinha")
	-- na lição, só conta o que já se abre nela: a bolinha não chama para uma porta trancada
	local early, few = M.Waiting({ Tutorial = 2, Night = { Money = 1 }, Missions = state.Missions }, { Gifts = 3, Base = 1 })
	t.check(early.Base == 2 and early.Gifts == nil and early.Missions == nil and few == 2, "na lição, só a BASE")
	-- o que o servidor não mandou, ou mandou torto, não derruba nem inventa
	for i, bad in { false, 5, "x", {}, { Missions = 3, Album = "x", Night = 7 }, { Missions = { List = { {}, 4, { Goal = "a", Have = 1 }, { Goal = 0, Have = 0 } } }, Album = { Wait = -2 } }, { Album = { Wait = 0 / 0 } } } :: { any } do
		local ok, got, n = pcall(M.Waiting, bad or nil, { Gifts = 0 / 0, Base = -1, Album = math.huge } :: any)
		t.check(ok and type(got) == "table" and next(got) == nil and n == 0, "um State torto (" .. i .. "): " .. tostring(got))
	end
	t.eq(M.Mark(0), "")
	t.eq(M.Mark(-1), "")
	t.eq(M.Mark(1), "1")
	t.eq(M.Mark(9), "9")
	t.eq(M.Mark(10), "9+", "a bolinha é pequena")

	---------------------------------------------------------------- dá para melhorar a base: um convite, fora da soma
	local rich = { Wallet = 1e9, Parts = 0, House = 1, Fence = 1, Farm = 1, Stamina = 1, Treadmill = { Tier = "Comum", Level = 1 }, Weapons = {}, Decoders = {}, Pistons = {} }
	t.eq(M.Better(rich), true, "com dinheiro, dá")
	local poor = table.clone(rich)
	poor.Wallet = 0
	t.eq(M.Better(poor), false, "sem dinheiro, não")
	for _, bad in { false, 5, {} } :: { any } do
		t.eq(M.Better(bad or nil), false, "um State torto não acende nada")
	end
	local _, still = M.Waiting(rich)
	t.eq(still, 0, "e não conta na bolinha")

	---------------------------------------------------------------- na lição, os que ainda não funcionam ficam trancados
	for step = 1, STEPS do
		local locked = M.Locked({ Tutorial = step })
		t.check(not locked.Base and not locked.Heists and not locked.Settings and not locked.Dance, "a lição usa a BASE e os GOLPES; os ajustes e as danças não atrapalham")
		t.check(locked.Gifts and locked.Missions and locked.Album and locked.Gang and locked.Card and locked.Garage and locked.Dispute, "o resto espera, no passo " .. step)
	end
	t.eq(next(M.Locked({ Tutorial = STEPS + 1 })), nil, "acabou a lição: tudo aberto")
	t.eq(next(M.Locked(nil)), nil, "o State ainda não chegou")

	---------------------------------------------------------------- a mochila: os decodificadores na frente, com o número mesmo quando é zero
	local bag = M.Bag({ Decoders = { Comum = 3, Raro = 1 }, Parts = 6, Looks = { Cookies = 2 }, Escape = { Smoke = 2, Banana = 0 }, Weapons = {} })
	local line = {}
	for _, item in bag do
		table.insert(line, item.Id .. item.Count)
		t.check(AssetIds[item.Icon] ~= nil and AssetIds[item.Icon] ~= "", item.Id .. ": tem desenho que já está no jogo")
	end
	t.eq(table.concat(line, " "), "Comum3 Raro1 Epico0 Parts6 Cookies2 Smoke2 Banana0")
	for i = 1, 3 do
		t.check(Config.Decoders[bag[i].Id] ~= nil and Config.UI.Kit.Tones[bag[i].Id] ~= nil, bag[i].Id .. ": um decodificador de verdade, com a cor da raridade dele")
	end
	t.eq(#M.Bag(nil), 7, "sem State, tudo zero, mas no lugar")
	-- a planta achada numa vitrine só aparece enquanto a arma dela não foi comprada
	local plan = M.Bag({ Blueprints = { Pistola = true, TacoAluminio = true }, Weapons = { TacoAluminio = 1 } })
	t.check(#plan == 8 and plan[8].Id == "Plan" and plan[8].Count == 1, "a planta que espera")
	t.eq(#M.Bag({ Blueprints = { Pistola = true }, Weapons = { Pistola = 1 } }), 7, "comprou: some")
	-- a bolsinha do cinto: só o que ela tem, do melhor para o comum
	local few3 = M.Decoders({ Decoders = { Comum = 3, Epico = 1 } })
	t.check(#few3 == 2 and few3[1].Id == "Epico" and few3[1].Count == 1 and few3[2].Id == "Comum" and few3[2].Count == 3, "o melhor na frente")
	t.eq(#M.Decoders({ Decoders = {} }), 0, "sem nenhum, ela some")
	t.eq(#M.Decoders(nil), 0)
	for id in Config.Decoders do
		if Config.Decoders[id].Enabled then
			t.eq(#M.Decoders({ Decoders = { [id] = 1 } }), 1, id .. ": aparece na bolsinha")
		end
	end

	---------------------------------------------------------------- o desenho: o primeiro que já tem número do Roblox
	t.eq(M.Picture({ "nao_existe", "casa" }), AssetIds.casa, "o novo ainda não chegou: o de antes")
	t.eq(M.Picture({ "nao_existe" }), "", "nenhum")
	t.eq(M.Picture({}), "")

	---------------------------------------------------------------- quando ele abre: nunca no meio de cena, fuga, briga ou com as mãos ocupadas
	t.eq(M.May({}), true)
	for _, reason in { "Title", "Cinema", "Comic", "Museum", "Scene", "Chased", "Fight", "Knocked", "Alarm", "Hidden", "Hands", "Holding", "Racing", "Dead" } do
		t.eq(M.May({ [reason] = true }), false, reason .. ": espera")
		t.eq(M.May({ [reason] = false }), true)
	end
	t.eq(M.May({ Carrying = true }), true, "andando com o malote, pode")
	t.eq(M.May({ Tutorial = true }), true, "na lição, pode: a seta leva a pessoa até ele")
	-- os motivos que vêm do ScreenTurn têm os nomes de lá (um nome trocado abriria o MENU no meio da fuga)
	local turn = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ScreenTurn.luau")
	for _, reason in { "Title", "Cinema", "Comic", "Museum", "Chased", "Knocked", "Alarm", "Hidden", "Holding", "Racing", "Dead" } do
		t.check(string.find(turn, "\n\t\t" .. reason .. " = ", 1, true) ~= nil, reason .. ": o ScreenTurn ainda diz este")
	end
	-- os que a tela junta ao ScreenTurn existem no jogo com estes nomes (as mãos ocupadas e a esteira quem marca é a própria tela; a pancada, o servidor)
	local panel = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/MenuPanel.luau")
	for _, q in { { "HandsBusy", "StarterPlayer/StarterPlayerScripts/HackGame.luau" }, { "Treading", "StarterPlayer/StarterPlayerScripts/TreadmillRun.luau" }, { "LastHit", "ServerScriptService/Game/Combat.luau" } } do
		local set = 'SetAttribute("' .. q[1] .. '"'
		t.check(string.find(panel, '"' .. q[1] .. '"', 1, true) ~= nil and string.find(t.readFile("avenida/src/" .. q[2]), set, 1, true) ~= nil, q[1] .. ": alguém marca, e o MENU lê")
	end
end
