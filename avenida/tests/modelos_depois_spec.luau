--[[
	O peso do carregamento: que modelos do Blender o aparelho baixa antes de o jogo começar (ModelNames, ModelStore) e a entrega dos outros com a pessoa já
	jogando (Game/ModelFeed). O caminho de verdade (uma ScreenGui no PlayerGui de um jogador) só se prova no Roblox.
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")

return function(t)
	local MN = t.require("ReplicatedStorage/Shared/ModelNames")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local F = Config.ModelFeed
	local CLIENT, SHARED = "avenida/src/StarterPlayer/StarterPlayerScripts/", "avenida/src/ReplicatedStorage/Shared/"

	-- três turmas, sem ninguém em duas --------------------------------------------------------------------------------------------------------------------
	local first, scenery, late = 0, {}, MN.LateList(Config.Models)
	local isLate = {}
	for i, name in late do
		isLate[name] = i
		t.check(MN.Late(name) and MN.ServerOnly(name) and not MN.Scenery(name), name .. " chega depois")
	end
	for name in Config.Models do
		if MN.Scenery(name) then
			table.insert(scenery, name)
			t.check(MN.ServerOnly(name) and not MN.Late(name), name .. " fica no servidor")
		elseif not MN.ServerOnly(name) then
			first += 1
		end
	end
	t.check(#scenery >= 300 and #late >= 90 and first >= 200 and first <= 420, `cenário {#scenery}, depois {#late}, no começo {first}`)
	for _, name in { "Casa1", "CasaVila2", "ArcoPraia", "Fachada" .. "Posto", "Predio8", "Muralha3", "LetreiroPosto", "TremCorreioDentro", "CantoFumaca", "MangaTonhao", "BigodeZe", "Andaime2" } do
		t.check(MN.Scenery(name), name .. " é só cenário")
	end
	-- o que o começo usa vem antes de o jogo começar: a abertura, o primeiro roubo, a primeira casa, a primeira arma, o que voa e o que a tela põe na rua
	for _, name in { "Viatura", "CascaBanana", "Fumacinha", "Malote", "Quepe", "Caixa", "FogoSaco", "CasaDentro1", "CasaDentro1En", "Chinelo", "NotaChao", "CarroVoador", "ArcoIris",
		"RuaBueiro", "SebeFalsa", "TremZ", "LojaSucata", "CarroForte", "Coroa", "CoroaRei", "TenisFoguete", "TenisDiamante", "TenisOuro", "MedalhaOuro", "QuadroJogos", "MuseuReliquia" } do
		t.check(Config.Models[name] ~= nil and not MN.ServerOnly(name), name .. " vai no começo")
	end
	-- os letreiros em inglês de cada casa antes da casa: a tela monta o salão assim que o modelo dele chega
	for level = 2, 4 do
		local home, words = isLate["CasaDentro" .. level], isLate["CasaDentro" .. level .. "En"]
		t.check(home ~= nil and (words == nil or words < home), "os letreiros da casa " .. level .. " chegam antes dela")
	end
	t.check(isLate.CasaDentro2 < isLate.PacPizza and isLate.MalaBancada < isLate.VeicRolima, "a casa antes dos presentes e dos veículos")

	-- nenhuma tela pede o cenário: nem pelo nome inteiro, nem montando o nome ("Casa" .. nível) -------------------------------------------------------------
	local files = {}
	for _, folder in { CLIENT, SHARED } do
		for _, file in fs.readDir(folder) do
			if string.sub(file, -5) == ".luau" and file ~= "ModelNames.luau" then
				local text = t.readFile(folder .. file)
				if file == "Config.luau" then -- a lista dos IDs diz o nome de todos
					local a = string.find(text, "Config.Models = {", 1, true) :: number
					local b = string.find(text, "\n}\n", a, true) :: number
					text = string.sub(text, 1, a) .. string.sub(text, b)
				end
				text = string.gsub(string.gsub(text, "%-%-%[%[.-%]%]", ""), "%-%-[^\n]*", "")
				files[(if folder == CLIENT then "tela " else "") .. file] = text
			end
		end
	end
	local set = {}
	for _, name in scenery do
		set[name] = true
	end
	-- a mesma palavra, para outra coisa: o som e o efeito da porta do trem, e o capacete que é uma peça do Doutor Tatu
	local WORDS = { ["tela TrainFX.luau TremPorta"] = true, ["tela TunnelHole.luau Capacete"] = true }
	-- e estes a tela procura no terreno que já está no mapa, não no depósito
	local MAP = { ["tela DisputeKit.luau Casa"] = true }
	for file, text in files do
		for quoted in string.gmatch(text, '"(%u%w+)"') do
			t.check(not set[quoted] or WORDS[file .. " " .. quoted] or not string.find(file, "tela", 1, true), `{file} usa {quoted}, que fica só no servidor`)
		end
		for prefix in string.gmatch(text, '"(%u%w%w%w+)" %.%.') do
			local hit = nil
			for _, name in scenery do
				if string.sub(name, 1, #prefix) == prefix and string.match(string.sub(name, #prefix + 1), "^%d+%a*$") then
					hit = name
				end
			end
			t.check(not hit or MAP[file .. " " .. prefix] or not string.find(file, "tela", 1, true), `{file} monta "{prefix}" .. n, e {hit} fica só no servidor`)
		end
	end

	-- as caixas ---------------------------------------------------------------------------------------------------------------------------------------------
	local Feed = luau.load(t.readFile("avenida/src/ServerScriptService/Game/ModelFeed.luau"), { debugName = "ModelFeed", environment = setmetatable({
		game = { GetService = function(_, name)
			return { Shared = { Config = Config, ModelNames = MN }, Name = name }
		end },
		script = { Parent = { Registry = {} } },
		require = function(module) return module end,
	}, { __index = getfenv() }) })()
	local function world(sizes: { { any } }, missing: { [string]: boolean }?)
		local w = { now = 100, sent = {}, open = 0, done = {}, everyone = 0, missing = missing or {} }
		local names, size = {}, {}
		for _, row in sizes do
			table.insert(names, row[1])
			size[row[1]] = row[2]
		end
		w.feed = Feed.Make({
			Now = function() return w.now end,
			Names = names,
			Find = function(name) return if w.missing[name] then nil else name end,
			Parts = function(model) return size[model] end,
			Send = function(player, turn, models)
				w.open += 1
				table.insert(w.sent, `{player}{turn}:{table.concat(models, "+")}`)
				return { player, turn }
			end,
			Drop = function() w.open -= 1 end,
			Done = function(player, seconds, boxes) table.insert(w.done, `{player} {seconds} s {boxes}`) end,
			Everyone = function() w.everyone += 1 end,
		})
		return w
	end
	local list = { { "a", F.Parts * 0.5 }, { "b", F.Parts * 0.4 }, { "c", F.Parts * 2 }, { "d", 5 }, { "e", 5 } }
	local w = world(list)
	w.feed.Ask("P", 1)
	t.eq(#w.sent, 0, "só começa quando a tela diz 0")
	w.feed.Ask("P", 0)
	t.eq(w.sent[1], "P1:a+b+d", "enche a caixa sem passar de Parts, na ordem")
	w.feed.Ask("P", 0)
	w.feed.Ask("P", 7)
	w.feed.Ask("P", "1")
	t.check(#w.sent == 1 and w.open == 1, "pedido repetido ou inventado não anda nem deixa duas caixas abertas")
	w.now += 3
	w.feed.Ask("P", 1)
	t.eq(w.sent[2], "P2:c", "o que é maior que uma caixa vai sozinho")
	w.feed.Ask("P", 2)
	t.eq(w.sent[3], "P3:e")
	t.eq(#w.done, 0)
	w.feed.Ask("P", 3)
	t.check(#w.sent == 3 and w.open == 0 and w.done[1] == "P 3 s 3", "acabou: nenhuma caixa fica no jogador, e a conta sai uma vez")
	w.feed.Ask("P", 3)
	w.feed.Ask("P", 0)
	t.check(#w.sent == 3 and #w.done == 1, "não manda tudo de novo")
	-- cada um tem as suas; quem sai leva a dele embora
	w.feed.Ask("Q", 0)
	t.eq(w.sent[4], "Q1:a+b+d")
	w.feed.Leave("Q")
	t.eq(w.open, 0)
	w.feed.Leave("Q")
	-- um modelo que o Roblox demorou a mandar: vai depois, para quem já tinha acabado e para quem está no meio
	w = world(list, { a = true })
	w.feed.Ask("P", 0)
	t.eq(w.sent[1], "P1:b+d+e")
	w.feed.Ask("P", 1)
	w.feed.Ask("P", 2)
	t.eq(#w.done, 1)
	w.missing.a = nil
	w.feed.Came("outro")
	t.eq(#w.sent, 2)
	w.feed.Came("a")
	t.eq(w.sent[3], "P3:a", "quem já tinha tudo recebe o que faltava")
	w.feed.Ask("P", 3)
	t.check(#w.done == 1 and w.open == 0)
	-- um modelo que não chegou inteiro (o celular dormiu no meio) vai de novo, até Again vezes; nome de fora da caixa não vale
	w = world({ { "a", 5 }, { "b", 5 } })
	w.feed.Ask("P", 0)
	w.feed.Ask("P", 1, { "b", "a_senha", 7 })
	t.eq(w.sent[2], "P2:b", "só o que faltou")
	w.feed.Ask("P", 2, { "b", "a" })
	t.eq(w.sent[3], "P3:b", "o a chegou na outra caixa: não vai de novo")
	w.feed.Ask("P", 3, { "b" })
	t.check(#w.sent == F.Again + 1 and #w.done == 1 and w.open == 0, "desiste dele depois de Again vezes, sem laço sem fim")
	w.feed.Ask("P", 3, "b")
	t.eq(#w.sent, F.Again + 1)
	-- a primeira caixa que não volta: o caminho não funciona, e tudo vai para todos, uma vez só. Quem já respondeu uma vez só está com a internet lenta
	w = world(list)
	w.feed.Ask("P", 0)
	w.now += F.Give - 1
	w.feed.Check()
	t.eq(w.everyone, 0)
	w.now += 2
	w.feed.Check()
	w.feed.Check()
	w.feed.Ask("P", 1)
	t.check(w.everyone == 1 and #w.sent == 1 and w.open == 0, "desiste uma vez, e a caixa parada sai do jogador")
	-- se a de alguém já voltou neste servidor, o caminho funciona: um que não responde (de propósito ou não) não muda o jogo dos outros
	w = world(list)
	w.feed.Ask("Q", 0)
	w.feed.Ask("Q", 1)
	w.feed.Ask("P", 0)
	w.now += F.Give * 3
	w.feed.Check()
	t.eq(w.everyone, 0, "um só não leva todos para o carregamento pesado")
	w = world(list)
	w.feed.Ask("P", 0)
	w.feed.Ask("P", 1)
	w.now += F.Give * 3
	w.feed.Check()
	t.eq(w.everyone, 0, "lento não é quebrado")

	-- os números: enche depressa sem engasgar, e a tela desiste de uma caixa antes de o servidor desistir das caixas
	t.check(F.Parts >= 30 and F.Parts <= 120 and F.Gap >= 0.1 and F.Gap <= 0.5 and F.Patience < F.Give, "os números")
	t.check(F.Rate >= 2 / F.Gap / 3, "o limite de pedidos não segura a fila")
	-- a caixa não some quando o boneco renasce, nem aparece na tela; e a tela copia antes de pedir a próxima (a do servidor vai embora)
	local server, screen = t.readFile("avenida/src/ServerScriptService/Game/ModelFeed.luau"), t.readFile(CLIENT .. "ModelFeed.luau")
	t.check(string.find(server, "box.Name, box.ResetOnSpawn, box.Enabled = Config.ModelFeed.Box, false, false", 1, true) ~= nil, "a caixa")
	t.check(string.find(screen, "model:Clone()", 1, true) ~= nil and string.find(screen, 'remote:FireServer(box:GetAttribute("Turn"), missing)', 1, true) ~= nil, "guarda e pede")
	-- o boneco de quem é novo nasce no começo do filme, e a lição anda junto: nem um nem outro quer dizer que o filme acabou
	local wait = string.match(screen, "while player:GetAttribute%(\"Landed\"%)[^\n]+") or ""
	t.check(wait ~= "" and not string.find(wait, "Tutorial", 1, true), "os modelos esperam o filme acabar")
	-- o miolo do Banco só vai para as telas no golpe (o Cofrao o empresta): no mapa ele espera em blocos
	for _, name in { "CofraoSala", "CofraoRelogio", "CofraoMontanha" } do
		t.check(MN.ServerOnly(name) and not MN.Scenery(name) and not MN.Late(name), name .. " fica no servidor até o golpe")
	end
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Game/Swaps.luau"), "if ours(name) or ModelStore.Here(name) then ModelStore.Find(name) else nil", 1, true) ~= nil, "e o Swaps o deixa em paz")
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Main.server.luau"), '"ModelFeed"', 1, true) ~= nil, "o servidor liga")
	t.check(string.find(t.readFile(CLIENT .. "ClientMain.client.luau"), '"ModelFeed"', 1, true) ~= nil, "a tela liga")
end
