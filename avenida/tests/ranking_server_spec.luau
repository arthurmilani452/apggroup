-- Ranking no servidor (Game/Ranking.Make) com DataStores, relógio e jogadores falsos, e o que ele mudou nos outros arquivos.
-- Só no Lune (luau.load): dentro do Roblox quem confere o servidor é o tools/smoke/ranking_check.py
local luau = require("@lune/luau")

return function(t)
	local Ranking = t.require("ServerScriptService/Game/Ranking")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local C = Config.Ranking
	local MONDAY = 1797811200 + 3 * 3600 -- 2026-12-21 00:00 de Brasília: começa a semana 2026-52
	local WEEK = C.WeekPrefix .. "2026-52"

	local function world()
		local w = { now = MONDAY + 3600, players = {}, stores = {}, writes = {}, fail = false, published = {}, notes = {}, events = {}, logs = 0, waits = 0, stats = {}, asked = {}, first = {} }
		local function store(name)
			if w.fail then
				error("502 DataStore fora do ar")
			end
			w.stores[name] = w.stores[name] or {}
			return {
				SetAsync = function(_, key, value)
					if w.fail then
						error("502 DataStore fora do ar")
					end
					w.stores[name][key] = value
					table.insert(w.writes, name .. "|" .. key .. "|" .. value)
				end,
				GetSortedAsync = function(_, ascending, size, min)
					t.check(ascending == false and size >= C.Top and min == 1, "pede do maior para o menor, sem os zerados")
					local rows = {}
					for key, value in w.stores[name] do
						if value >= min then
							table.insert(rows, { key = key, value = value })
						end
					end
					table.sort(rows, function(a, b)
						return a.value > b.value
					end)
					for i = #rows, size + 1, -1 do
						rows[i] = nil
					end
					return { GetCurrentPage = function() return rows end }
				end,
			}
		end
		w.sys = Ranking.Make({
			Store = store,
			Now = function() return w.now end,
			Players = function() return table.clone(w.players) end,
			Profile = function(player) return player.profile end,
			NameOf = function(id)
				table.insert(w.asked, id)
				if id == 666 then
					error("conta apagada")
				end
				return "Nome" .. id
			end,
			SetStat = function(player, value) w.stats[player] = value end,
			Publish = function(board, rows) w.published[board] = rows end,
			First = function(id) table.insert(w.first, id or 0) end,
			Notify = function(key, args) table.insert(w.notes, key .. ":" .. args.name) end,
			Event = function(player, name) table.insert(w.events, name .. ":" .. player.UserId) end,
			Wait = function() w.waits += 1 end,
			Later = function(fn) fn() end,
			Log = function() w.logs += 1 end,
		})
		return w
	end
	local function join(w, id, wallet, vault, week)
		local p = { UserId = id, Name = "P" .. id, DisplayName = "Apelido" .. id, profile = { CanSave = true, Data = { Wallet = wallet, Vault = vault or 0, Week = week or { Key = "", Earned = 0 } } } }
		table.insert(w.players, p)
		return p
	end

	-- lista do canto: carteira + cofre, sem centavos
	local w = world()
	local a = join(w, 1, 100, 37.9)
	w.sys.Changed(a)
	t.eq(w.stats[a], 137, "leaderstats = carteira + cofre")
	a.profile.Data.Wallet = 40
	w.sys.Changed(a)
	t.eq(w.stats[a], 77, "gastou: a lista desce")
	w.sys.Changed({ UserId = 9 }) -- sem save: não dá erro nem número
	w.sys.Earned({ UserId = 9 }, 50)

	-- ganho da semana: junta os centavos da base e não perde nada
	for _ = 1, 10 do
		w.sys.Earned(a, 0.3)
	end
	t.check(math.abs(a.profile.Data.Week.Earned - 3) <= 1, "os centavos da renda juntam: " .. a.profile.Data.Week.Earned)
	w.sys.Earned(a, 500)
	t.check(a.profile.Data.Week.Earned >= 502, "a entrega soma")
	t.eq(a.profile.Data.Week.Key, "2026-52", "chave da semana")
	local old = join(w, 2, 0, 0, { Key = "2026-51", Earned = 9000 })
	w.sys.Earned(old, 10)
	t.eq(old.profile.Data.Week.Key .. ":" .. old.profile.Data.Week.Earned, "2026-52:10", "semana virou: zera e conta na nova")
	local noWeek = join(w, 3, 5)
	noWeek.profile.Data.Week = nil
	w.sys.Earned(noWeek, 7)
	t.eq(noWeek.profile.Data.Week.Earned, 7, "save sem Week: cria")

	-- gravar só quem mudou
	w = world()
	a = join(w, 1, 1000)
	local b = join(w, 2, 0)
	w.sys.Earned(a, 1000)
	w.sys.WriteAll()
	t.eq(w.stores[C.NowStore]["1"], 1000, "grava o dinheiro de agora")
	t.eq(w.stores[WEEK]["1"], 1000, "grava o ganho da semana")
	t.eq(w.stores[C.NowStore]["2"], 0, "quem perdeu tudo desce no geral")
	t.eq(w.stores[WEEK]["2"], nil, "sem ganho na semana não grava")
	t.eq(#w.writes, 3, "três gravações")
	t.check(w.waits >= 3, "espera entre as chamadas")
	w.sys.WriteAll()
	t.eq(#w.writes, 3, "ninguém mudou: não grava de novo")
	b.profile.Data.Wallet = 5
	w.sys.WriteAll()
	t.eq(#w.writes, 4, "só quem mudou")
	-- save que não carregou nunca vai para o ranking
	local ghost = join(w, 7, 999999)
	ghost.profile.CanSave = false
	w.sys.WriteAll()
	t.eq(w.stores[C.NowStore]["7"], nil, "sem save carregado não grava")

	-- saiu: grava uma vez, com o valor da hora
	a.profile.Data.Wallet = 4321
	table.remove(w.players, 1)
	local n = #w.writes
	w.sys.OnPlayerRemoving(a)
	w.sys.OnPlayerRemoving(a)
	t.eq(w.stores[C.NowStore]["1"], 4321, "saiu e gravou")
	t.eq(#w.writes, n + 1, "uma vez só, e só o que mudou")
	t.eq(w.sys.Pending(), 0, "nada pendente")
	w.sys.OnPlayerRemoving({ UserId = 12 }) -- saiu antes de carregar

	-- ler e publicar: primeira leitura não avisa; depois avisa só quem entrou e está neste servidor
	w = world()
	w.stores[C.NowStore] = { ["50"] = 900, ["51"] = 800, ["666"] = 700, lixo = 5000 }
	w.sys.ReadAll()
	local now = w.published.Now
	t.eq(#now, 3, "três no Top (a chave estranha fica de fora)")
	t.eq(now[1].Id .. now[1].Name .. now[1].Value, "50Nome50900", "Id, nome e valor")
	t.eq(now[3].Name, "", "conta apagada: sem nome, sem erro")
	t.eq(type(w.published.Week), "table", "a semana vazia também publica (lista vazia, não 'carregando')")
	t.eq(#w.notes, 0, "primeira leitura: ninguém é avisado")
	local c = join(w, 3, 5000)
	w.stores[C.NowStore]["60"] = 6000 -- entrou por outro servidor
	w.sys.Earned(c, 40)
	w.sys.WriteAll()
	w.sys.ReadAll()
	t.eq(table.concat(w.notes, " "), "RANKING_ENTERED:P3 RANKING_ENTERED_WEEK:P3", "avisa só quem entrou e está aqui, com o nome público")
	t.eq(table.concat(w.events, " "), "top10_geral:3 top10_semana:3", "analytics")
	t.eq(w.published.Now[2].Name, "P3", "quem está aqui usa o nome da conta")
	w.sys.ReadAll()
	t.eq(#w.notes, 2, "continua no Top: não avisa de novo")
	t.eq(table.concat(w.first, ","), "50,60,60", "o boneco da praça segue o primeiro do geral")
	t.eq(table.concat(w.asked, ","), "50,51,666,60,666,666", "o nome fica guardado: só o que falhou é pedido de novo")

	-- semana nova: a lista zera e a primeira leitura dela não avisa
	w.now += 7 * 86400
	w.sys.ReadAll()
	t.eq(#w.published.Week, 0, "semana virou: painel vazio")
	t.eq(#w.notes, 2, "semana virou: ninguém avisado na primeira leitura")

	-- ninguém no Top: sem boneco
	local empty = world()
	empty.sys.ReadAll()
	t.eq(empty.first[1], 0, "lista vazia: sem boneco")

	-- conta de teste do dono
	local exclude = C.Exclude
	C.Exclude = { 3 }
	w.stores[C.NowStore]["3"] = 1e9
	c.profile.Data.Wallet = 1e9 + 1
	w.sys.WriteAll()
	w.sys.ReadAll()
	C.Exclude = exclude
	for _, row in w.published.Now do
		t.check(row.Id ~= 3, "fica de fora: a conta de teste não aparece")
	end
	t.eq(w.stores[C.NowStore]["3"], 1e9, "e não grava")

	-- DataStore falhando: nada quebra, o painel fica como estava, um aviso por volta, e a próxima volta grava
	w = world()
	w.stores[C.NowStore] = { ["50"] = 900 }
	w.sys.ReadAll()
	local keep = w.published.Now
	a, b = join(w, 1, 1000), join(w, 2, 2000)
	w.fail = true
	w.sys.WriteAll()
	t.eq(w.logs, 1, "um aviso só por volta de gravação")
	w.sys.ReadAll()
	t.check(w.published.Now == keep, "DataStore falhando: o Now fica o de antes")
	w.sys.Changed(a)
	t.eq(w.stats[a], 1000, "a lista do canto continua certa")
	w.sys.OnPlayerRemoving(b)
	t.eq(w.sys.Pending(), 0, "a saída desiste depois das tentativas")
	w.fail = false
	w.sys.WriteAll()
	t.eq(w.stores[C.NowStore]["1"], 1000, "a próxima volta grava")

	-- o save antigo (sem o Week) ganha o padrão: o defaultData e o fill de verdade do Data.luau (o módulo inteiro usa serviços do Roblox)
	local text = t.readFile("avenida/src/ServerScriptService/Game/Data.luau")
	local function piece(name)
		local code = string.match(text, "\n(local function " .. name .. "%(.-\nend\n)")
		t.check(code ~= nil, "achou o " .. name)
		return code or ""
	end
	local load = luau.load(piece("defaultData") .. piece("fill") .. "return function(data) fill(data, defaultData()) return data end")
	local reconcile = load()
	local old = reconcile({ Wallet = 700, Vault = 12.5, House = 2 }) -- um save de antes do ranking
	t.eq(type(old.Week), "table", "Week existe")
	t.eq(old.Week.Key, "", "chave vazia")
	t.eq(old.Week.Earned, 0, "nada ganho")
	t.eq(old.Wallet, 700, "a carteira não muda")
	t.eq(old.Vault, 12.5, "o cofre não muda")
	local new = reconcile({ Week = { Key = "2026-52", Earned = 900 } })
	t.eq(new.Week.Key .. ":" .. new.Week.Earned, "2026-52:900", "o ganho salvo não muda")
	t.check(reconcile({}).Week ~= reconcile({}).Week, "cada jogador tem a sua tabela")

	-- os ganchos: onde o dinheiro é ganho (e onde não é)
	local function code(name)
		return t.readFile("avenida/src/ServerScriptService/Game/" .. name .. ".luau")
	end
	local function count(text, piece)
		return select(2, string.gsub(text, piece, ""))
	end
	t.eq(count(code("Carry"), "Registry%.Ranking%.Earned"), 1, "Carry: só a entrega")
	t.eq(count(code("Invasion"), "Registry%.Ranking%.Earned"), 1, "Invasion: só a parte do invasor")
	t.eq(count(code("Economy"), "Registry%.Ranking%.Earned"), 1, "Economy: um ganho (o cofre parado e a farm usam o mesmo)")
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Main.server.luau"), '"Economy", "Ranking"', 1, true) ~= nil, "Main liga o Ranking depois do Economy")
	local hud = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/Hud.luau")
	t.check(string.find(hud, "RankingRules.ListShown(UserInputService.TouchEnabled, view.X, view.Y)", 1, true) ~= nil, "o Hud usa a regra")
end
