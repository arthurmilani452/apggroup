-- A COROA DA AVENIDA: as contas (Shared/CrownRules), o servidor (Game/Crown, com bases e envios de mentira) e onde ela entra no jogo.
local luau = require("@lune/luau")

return function(t)
	local R = t.require("ReplicatedStorage/Shared/CrownRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local C = Config.Crown
	local T0 = 1798200000

	-- os números do contrato -------------------------------------------------------------------------------------------------
	t.eq(C.Bonus, 1.1, "10% a mais na máquina")
	t.eq(C.Rest, 120, "2 minutos sem poder ser tomada de novo")
	t.eq(C.Fly, 3, "o voo leva 3 s")
	t.check(C.Scene <= 3, "a cena de quem ganhou dura no máximo 3 s")
	t.check(C.Gold / C.GoldEvery <= 0.25, "nota de ouro no máximo um quarto do tempo: sempre, a base completa sairia 3,4% mais cedo")
	t.eq(#C.Seat, #Config.PlotLook.House + 1, "um lugar no telhado para cada casa e, no fim, o do prédio")

	-- sem dono, vai para quem mais imprime ----------------------------------------------------------------------------------------
	local function base(plot, income, over)
		local b = { Plot = plot, Id = 100 + plot, Name = "P" .. plot, Income = income, Since = plot }
		for k, v in over or {} do
			b[k] = v
		end
		return b
	end
	t.eq(R.Best({}), nil, "ninguém: sem coroa")
	t.eq(R.Best({ base(1, 8), base(2, 55), base(3, 30) }).Plot, 2, "a máquina que mais imprime")
	t.eq(R.Best({ base(1, 55, { Neighbor = true }), base(2, 55) }).Plot, 2, "empate com o vizinho: gente de verdade")
	t.eq(R.Best({ base(1, 55, { Since = 9 }), base(2, 55, { Since = 3 }) }).Plot, 2, "empate: quem está há mais tempo no servidor")
	t.eq(R.Best({ base(4, 55, { Since = 3 }), base(2, 55, { Since = 3 }) }).Plot, 2, "empate em tudo: o terreno de número menor (toda vez o mesmo)")
	t.eq(R.Best({ base(1, 8), base(2, 190, { Off = true }) }).Plot, 1, "de novato ou na lição ainda não concorre")
	t.eq(R.Best({ base(1, 0 / 0), base(2, 2) }).Plot, 2, "conta torta não ganha")

	-- o estado: quem está com ela -------------------------------------------------------------------------------------------------
	local s = R.New()
	t.eq(R.Settle(s, {}, T0), false, "sem ninguém nada muda")
	t.eq(s.Plot, nil, "sem dono")
	t.eq(R.Settle(s, { base(1, 8), base(2, 55) }, T0), true, "ganhou dono")
	t.eq(s.Plot .. " " .. s.Id .. " " .. s.Name .. " " .. s.How .. " " .. tostring(s.From), "2 102 P2 best nil", "a melhor máquina, vinda de lugar nenhum")
	t.eq(R.Settle(s, { base(1, 350), base(2, 55) }, T0 + 60), false, "alguém passou dele: a coroa não sai sozinha, tem de ser tomada")
	t.eq(R.Settle(s, { base(1, 8), base(3, 4) }, T0 + 90), true, "o dono saiu do jogo")
	t.eq(s.Plot .. " " .. s.From .. " " .. s.How, "1 2 best", "a próxima melhor; e o voo sai do telhado de antes")
	t.eq(R.Settle(s, { base(5, 8, { Id = 101 }) }, T0 + 95), true, "a mesma pessoa em outro terreno")
	t.eq(s.Plot .. " " .. s.Id .. " " .. s.From, "5 101 1", "a coroa vai junto")
	t.eq(R.Settle(s, {}, T0 + 100), true, "todos saíram")
	t.eq(tostring(s.Plot) .. " " .. tostring(s.Id), "nil nil", "sem dono de novo")

	-- tomar: a marca no malote e a entrega -------------------------------------------------------------------------------------------
	s = R.New()
	R.Settle(s, { base(1, 8), base(2, 55) }, T0)
	t.eq(R.Mark(s, 1, 103, T0 + 500), nil, "roubou outra base: o malote é comum")
	t.eq(R.Mark(s, 2, 102, T0 + 500), nil, "o próprio dono, nunca")
	t.eq(R.Mark(s, 2, 103, T0 + 119), nil, "acabou de trocar: 2 minutos de descanso")
	local mark = R.Mark(s, 2, 103, T0 + 120)
	t.check(mark ~= nil, "passou o descanso: o malote leva a marca")
	t.eq(R.RestLeft(s, T0 + 30), 90, "quanto falta do descanso")
	t.eq(R.RestLeft(s, T0 + 500), 0, "nada")
	t.eq(R.Takes(s, mark, 103), true, "chegou em casa: leva")
	t.eq(R.Takes(s, mark, 104), true, "outra pessoa pegou do chão e entregou: é dela")
	t.eq(R.Takes(s, mark, 102), false, "o dono de volta com o malote: fica como está")
	for _, bad in { false, "1", 0 / 0, 99, -1 } :: { any } do
		t.eq(R.Takes(s, bad, 103), false, "marca torta: " .. tostring(bad))
	end
	t.eq(R.Takes(s, nil, 103), false, "sem marca")
	local other = R.Mark(s, 2, 104, T0 + 121) -- dois ladrões na mesma invasão
	R.Take(s, base(3, 4), T0 + 200)
	t.eq(s.Plot .. " " .. s.Id .. " " .. s.From .. " " .. s.How, "3 103 2 took", "a coroa voa da casa de antes para a de quem entregou, mesmo com a máquina pior")
	t.eq(R.RestLeft(s, T0 + 200), 120, "e descansa")
	t.eq(R.Takes(s, other, 104), false, "o segundo malote da mesma invasão chegou tarde: só o dinheiro")
	-- o dono desistiu e saiu com o ladrão no caminho: a coroa foi para outra base, e a marca continua valendo
	s = R.New()
	R.Settle(s, { base(1, 8), base(2, 55) }, T0)
	mark = R.Mark(s, 2, 103, T0 + 300)
	R.Settle(s, { base(1, 8) }, T0 + 310)
	t.eq(s.Plot, 1, "passou para a próxima")
	t.eq(R.Takes(s, mark, 103), true, "sair do jogo não salva a coroa de quem já foi roubado")

	-- o vizinho que está fora do jogo não perde nada, e a casa dele só abre uma vez por dia para cada um: lá a coroa não descansa
	s = R.New()
	R.Settle(s, { base(1, 8), base(5, 55, { Neighbor = true }) }, T0)
	t.check(R.Mark(s, 5, 101, T0 + 1) ~= nil, "na casa do vizinho dá para levar na hora")
	t.eq(R.RestLeft(s, T0 + 1), 0, "sem descanso nenhum")
	R.Settle(s, { base(1, 8) }, T0 + 50)
	t.eq(R.Mark(s, 1, 105, T0 + 51), nil, "foi para a casa de gente: volta a descansar")
	t.eq(R.RestLeft(s, T0 + 51), C.Rest - 1, "os 2 minutos")
	R.Settle(s, { base(6, 30, { Neighbor = true }) }, T0 + 60)
	t.check(R.Mark(s, 6, 101, T0 + 61) ~= nil, "o dono saiu e ela voou para um vizinho: quem correr para lá leva")

	-- as notas de ouro: um quarto de cada hora ------------------------------------------------------------------------------------------
	local start, stop = R.Gold(0, T0)
	t.eq(start - T0 .. " " .. stop - T0, "0 900", "a primeira vez: começa já, 15 minutos")
	start, stop = R.Gold(T0, T0 + 899)
	t.eq(start - T0 .. " " .. stop - T0, "0 900", "ainda valendo")
	start, stop = R.Gold(T0, T0 + 3599)
	t.eq(start - T0 .. " " .. stop - T0, "0 900", "acabou, e a hora ainda não virou")
	start, stop = R.Gold(T0, T0 + 3600)
	t.eq(start - T0 .. " " .. stop - T0, "3600 4500", "uma hora depois: de novo")
	start = R.Gold(T0 + 9999, T0)
	t.eq(start, T0, "relógio do futuro no save: começa agora")
	local on = 0
	local last = 0
	for sec = 0, 6 * 3600 - 1, 10 do -- seis horas com a coroa na cabeça
		local a, b = R.Gold(last, T0 + sec)
		last = a
		on += if T0 + sec < b then 10 else 0
	end
	t.eq(on, 6 * 900, "em seis horas seguidas: uma hora e meia de nota de ouro")

	-- o save ----------------------------------------------------------------------------------------------------------------------------
	for name, raw in { nada = false, texto = "lixo", vazio = {}, torto = { Took = -3, Seconds = 0 / 0, Gold = "x" } } :: { [string]: any } do
		local c = R.Clean(if raw == false then nil else raw)
		t.eq(c.Took .. " " .. c.Seconds .. " " .. c.Gold, "0 0 0", "save " .. name)
	end
	local c = R.Clean({ Took = 4.7, Seconds = 90.5, Gold = T0 })
	t.eq(c.Took .. " " .. c.Seconds .. " " .. c.Gold - T0, "4 90.5 0", "o que presta fica")

	-- o voo: do telhado ao telhado, por cima da praça -----------------------------------------------------------------------------------
	local x, y, z = R.Arc(-100, 20, 0, 0, 30, 100, 0)
	t.eq(x .. " " .. y .. " " .. z, "-100 20 0", "sai do telhado de antes")
	x, y, z = R.Arc(-100, 20, 0, 0, 30, 100, 1)
	t.eq(x .. " " .. y .. " " .. z, "0 30 100", "e pousa no novo")
	local top, before = 0, -math.huge
	for i = 0, 40 do
		local ax, ay = R.Arc(-100, 20, 0, 0, 30, 100, i / 40)
		top = math.max(top, ay)
		t.check(ax >= before, "sempre para a frente")
		before = ax
	end
	-- por cima das árvores e da estátua, e baixo o bastante para quem está na praça olhando para a frente ver passar
	t.check(top > 38 and top < 52, "passa alto, sem sair da vista: " .. top)
	x, y, z = R.Arc(-100, 20, 0, 0, 30, 100, 7)
	t.eq(x .. " " .. y .. " " .. z, "0 30 100", "depois do fim fica no lugar")
	local _, near = R.Arc(0, 20, 0, 60, 20, 0, 0.5)
	local _, far = R.Arc(0, 20, 0, 300, 20, 0, 0.5)
	t.check(near < far, "casas vizinhas: um pulo mais baixo")

	-- o servidor, com as bases e os envios de mentira ---------------------------------------------------------------------------------------
	local Crown = t.require("ServerScriptService/Game/Crown")
	Crown.Warn = function() end
	local A, B, X = { UserId = 1, DisplayName = "Ana" }, { UserId = 2, DisplayName = "Beto" }, { UserId = 3, DisplayName = "Xico" }
	local function world()
		local w: any = { log = {}, told = {}, now = T0, gang = false, income = { [1] = 8, [2] = 55, [3] = 4 }, here = { A, B, X }, off = {}, neighbors = {} }
		w.profiles = {}
		for _, who in { A, B, X } do
			w.profiles[who.UserId] = { Data = { Farm = 1, Crown = { Took = 0, Seconds = 0, Gold = 0 } }, CanSave = true, Final = false }
		end
		w.system = Crown.Make({
			Profile = function(who) return w.profiles[who.UserId] end,
			Now = function() return w.now end,
			Bases = function()
				local out = table.clone(w.neighbors)
				for i, who in w.here do
					table.insert(out, { Plot = if w.plots then w.plots[who.UserId] or who.UserId else who.UserId, Id = who.UserId, Name = who.DisplayName, Income = w.income[who.UserId], Since = i, Player = who, Off = w.off[who.UserId] })
				end
				return out
			end,
			Same = function() return w.gang end,
			Changed = function(state, prev)
				table.insert(w.log, (state.Name or "ninguém") .. " " .. (state.How or "") .. " de " .. (prev.Name or "ninguém"))
				for _, who in w.here do
					local key = R.Told(state, prev, who.UserId)
					if key then
						table.insert(w.told, who.DisplayName .. " " .. key)
					end
				end
				if w.broken then error("caiu") end
			end,
			Show = function(state, gold)
				w.shown = tostring(state.Plot) .. " " .. (if gold > w.now then "ouro" else "verde")
				if w.broken then error("caiu") end
			end,
		})
		function w.go(seconds)
			for _ = 1, seconds do
				w.now += 1
				w.system.Tick(1)
			end
		end
		-- o que o Invasion e o Carry fazem: a marca vai no registro do malote; na entrega, o Crown diz se a coroa veio junto
		function w.rob(thief, plot)
			return { Kind = "invasion", Amount = 100, Crown = w.system.Mark(thief, plot) }
		end
		function w.save(who)
			return w.profiles[who.UserId].Data.Crown
		end
		return w
	end

	local w = world()
	w.go(C.Settle - 1)
	t.eq(w.system.Holder(), nil, "servidor abrindo: espera todo mundo carregar")
	w.go(2)
	t.eq(w.system.Holder(), B, "a melhor máquina")
	t.eq(table.concat(w.log, ","), "Beto best de ninguém", "a tela sabe")
	t.eq(w.system.Times(B) .. " " .. w.system.Times(A), "1.1 1", "só a máquina dele rende 10% a mais")
	t.eq(w.shown, "2 ouro", "a tela recebe a base e as notas de ouro")
	w.go(C.Gold)
	t.eq(w.system.Times(B), 1, "acabaram as notas de ouro")
	w.go(C.GoldEvery - C.Gold)
	t.eq(w.system.Times(B), 1.1, "e uma hora depois elas voltam")
	t.eq(w.save(B).Took, 0, "ganhar sem roubar não conta como tomada")
	t.check(w.save(B).Seconds >= 3600, "o tempo com ela vai para o save")
	t.eq(w.save(A).Seconds, 0, "o dos outros não")

	w = world()
	w.go(C.Settle + 1)
	local m = w.rob(A, 2)
	t.eq(m.Crown, nil, "acabou de pousar: 2 minutos de descanso")
	w.go(C.Rest)
	t.eq(w.rob(A, 3).Crown, nil, "a casa do Xico não tem coroa")
	m = w.rob(A, 2)
	t.check(m.Crown ~= nil, "a Ana roubou a casa coroada")
	t.eq(w.system.Holder(), B, "com o saco na rua, a coroa ainda é dele")
	local got = w.system.OnDelivered(A, m)
	t.eq(got.From .. " " .. got.Count, "Beto 1", "entregou: a coroa é dela")
	t.eq(w.system.Holder(), A, "dona nova")
	t.eq(w.log[#w.log], "Ana took de Beto", "e todo mundo vê o voo")
	t.eq(w.save(A).Took .. " " .. w.save(B).Took, "1 0", "no save")
	t.eq(w.system.OnDelivered(A, m), nil, "o mesmo malote de novo: nada")
	t.eq(w.save(A).Took, 1, "conta uma vez só")
	t.eq(w.rob(B, 1).Crown, nil, "o Beto tem de esperar os 2 minutos")
	w.go(C.Rest)
	m = w.rob(B, 1)
	t.eq(w.system.OnDelivered(X, m).Count, 1, "o Beto caiu e o Xico levou o saco para casa: a coroa é do Xico")
	t.eq(w.system.Holder(), X, "quem entrega leva")
	t.eq(w.system.OnDelivered(A, { Kind = "shop", Amount = 5 }), nil, "malote de loja")
	t.eq(w.system.OnDelivered(A, nil), nil, "sem registro")

	-- a quadrilha: ninguém tira a coroa de um amigo pegando o saco do chão
	w = world()
	w.go(C.Settle + C.Rest + 1)
	m = w.rob(A, 2)
	w.gang = true
	t.eq(w.system.OnDelivered(X, m), nil, "o Xico é da quadrilha do Beto")
	t.eq(w.system.Holder(), B, "a coroa fica")
	-- novato (escudo) ou na lição: entrega, recebe o dinheiro, mas ainda não carrega a coroa (ninguém poderia invadir a casa dele)
	w = world()
	w.off[1] = true
	w.go(C.Settle + C.Rest + 1)
	m = w.rob(A, 2)
	t.eq(m.Crown, nil, "de escudo: o malote é comum")
	w.off[1] = nil
	m = w.rob(A, 2)
	w.off[1] = true
	t.eq(w.system.OnDelivered(A, m), nil, "nem na entrega")
	-- o dono saiu: vai para a próxima melhor na hora
	w = world()
	w.go(C.Settle + 1)
	w.here = { A, X }
	w.go(1)
	t.eq(w.system.Holder(), A, "a próxima melhor")
	-- sozinho com os vizinhos: a coroa pode estar na casa de um deles, e dá para ir buscar
	w = world()
	w.here = { A }
	w.neighbors = { { Plot = 5, Id = 900, Name = "Vizinho", Income = 15, Neighbor = true } }
	w.go(C.Settle + 5) -- quem corre direto para lá, sem esperar nada
	t.eq(w.system.Holder(), nil, "nenhum jogador daqui está com ela")
	t.eq(w.system.Where(), 5, "ela está na casa do vizinho")
	m = w.rob(A, 5)
	t.eq(w.system.OnDelivered(A, m).From, "Vizinho", "a Ana foi buscar")
	t.eq(w.system.Holder(), A, "e trouxe")
	w.go(3 * 3600)
	t.eq(w.system.Holder(), A, "e fica com ela enquanto ninguém tomar")
	-- a dona da casa vizinha entra no jogo: a casa agora é dela de verdade, e a coroa passa a valer, no mesmo terreno ou em outro
	for _, plot in { 5, 3 } do
		local label = if plot == 5 then "no mesmo terreno: " else "em outro terreno: "
		w = world()
		w.here = { A }
		w.neighbors = { { Plot = 5, Id = 3, Name = "Xico", Income = 90, Neighbor = true } }
		w.go(C.Settle + 5)
		t.eq(w.system.Holder(), nil, label .. "ela está com a casa de quem não está jogando")
		t.eq(table.concat(w.told, ","), "", label .. "ninguém daqui ganhou nem perdeu nada")
		w.neighbors, w.here, w.income[3], w.plots = {}, { A, X }, 90, { [3] = plot }
		w.go(1)
		t.eq(w.system.Holder(), X, label .. "o Xico entrou: é ele quem está com ela")
		t.eq(w.system.Where(), plot, label .. "na casa dele")
		t.eq(w.system.Times(X), 1.1, label .. "as notas de ouro valem")
		t.eq(table.concat(w.told, ","), "Xico CROWN_GOT", label .. "e só ele é avisado, uma vez")
		w.go(60)
		t.check(w.save(X).Seconds >= 59, label .. "o tempo com ela conta: " .. w.save(X).Seconds)
		t.eq(#w.told, 1, label .. "sem repetir o aviso")
		-- mudou de terreno já sendo o dono: a coroa voa junto, sem aviso nenhum
		w.plots[3] = 6
		w.go(2)
		t.eq(w.system.Where() .. " " .. #w.told, "6 1", label .. "trocou de casa: calado")
		-- saiu do jogo e a casa dele ficou de vizinha: a coroa fica lá, mas ninguém daqui está com ela
		w.here, w.neighbors = { A }, { { Plot = 6, Id = 3, Name = "Xico", Income = 90, Neighbor = true } }
		w.go(1)
		t.eq(w.system.Holder(), nil, label .. "saiu: não está mais com ninguém daqui")
		t.eq(#w.told, 1, label .. "e ninguém ganhou")
	end
	-- os avisos: quem perdeu, quem ganhou sem tomar e os outros. Quem tomou vê a cena
	do
		local before, took = { Id = 1, Here = true }, { Id = 2, Name = "Beto", How = "took" }
		t.eq(R.Told(took, before, 1), "CROWN_LOST", "quem perdeu")
		t.eq(R.Told(took, before, 2), nil, "quem tomou vê a cena")
		t.eq(R.Told(took, before, 3), "CROWN_TOOK", "os outros")
		t.eq(R.Told({ Id = 2, Name = "Beto", How = "best" }, before, 2), "CROWN_GOT", "o dono saiu e ela veio para mim")
		t.eq(R.Told({ Id = 2, Name = "Beto", How = "best" }, before, 3), nil, "os outros só veem o voo")
		t.eq(R.Told(took, { Id = 2, Here = true }, 3), nil, "quem a tomou mudou de terreno: não tomou de novo")
		t.eq(R.Told({}, before, 3), nil, "sem dono, nada a dizer")
	end
	-- quem ainda não pode levar a coroa fica sabendo quando começa a segurar o cofre, e não depois de gastar a vez do dia
	w = world()
	w.go(C.Settle + 1)
	local word = w.system.Stuck(A, 2)
	t.eq(word and word.Key .. " " .. word.Args.time, "CROWN_REST 2:00", "a coroa acabou de pousar: quanto falta")
	t.eq(w.system.Stuck(A, 3), nil, "na casa sem coroa, nada a dizer")
	t.eq(w.system.Stuck(B, 2), nil, "nem ao dono dela")
	w.go(C.Rest - Config.Invasion.StealHold)
	t.eq(w.system.Stuck(A, 2), nil, "falta menos que o tempo de segurar: já vai dar")
	w.go(5)
	w.off[1] = true
	word = w.system.Stuck(A, 2)
	t.eq(word and word.Key, "CROWN_ROOKIE", "de escudo ou na lição: leva só o dinheiro")
	w.off[1] = nil
	t.eq(w.system.Stuck(A, 2), nil, "pode levar: nada a dizer")
	w = world()
	w.here = { A }
	w.neighbors = { { Plot = 5, Id = 900, Name = "Vizinho", Income = 15, Neighbor = true } }
	w.go(C.Settle + 1)
	t.eq(w.system.Stuck(A, 5), nil, "no vizinho não há espera")
	w.off[1] = true
	word = w.system.Stuck(A, 5)
	t.eq(word and word.Key, "CROWN_ROOKIE", "o novato não gasta a vez do dia sem saber")
	-- save que não carregou ou só de leitura: não ganha nem perde nada
	w = world()
	w.profiles[1].CanSave = false
	w.go(C.Settle + C.Rest + 1)
	m = w.rob(A, 2)
	t.eq(if m.Crown then w.system.OnDelivered(A, m) else nil, nil, "save só de leitura: não toma")
	w = world()
	w.profiles[2].Data.Crown = nil
	w.go(C.Settle + 5)
	t.check(w.save(B).Seconds > 0, "save antigo, sem o campo: ele aparece")
	-- a tela caiu no meio: a regra não
	w = world()
	w.broken = true
	w.go(C.Settle + C.Rest + 1)
	m = w.rob(A, 2)
	t.eq(w.system.OnDelivered(A, m).Count, 1, "o envio falhou e a coroa trocou mesmo assim")

	-- os 10% são só do que a máquina imprime: o Economy e o Bonus de verdade, com as notas de ouro acesas e apagadas
	do
		local Bonus, Formulas = t.require("ServerScriptService/Game/Bonus"), t.require("ReplicatedStorage/Shared/Formulas")
		t.eq(Crown.Times(A), 1, "com a coroa desligada, ninguém ganha nada a mais")
		w = world()
		w.profiles[2].Data.Farm, w.profiles[2].Data.House, w.profiles[2].Data.Vault = 5, 2, 0
		local Registry = { Data = { Get = function(who) return w.profiles[who.UserId] end }, Bonus = Bonus, Crown = { Times = w.system.Times } }
		local source = t.readFile("avenida/src/ServerScriptService/Game/Economy.luau")
		local function under(path) -- o caminho de cada módulo, no lugar das instâncias do Roblox
			return setmetatable({}, { __index = function(_, name) return path .. name end })
		end
		local own: any = { ["ServerScriptService/Game/Registry"] = Registry, ["ServerScriptService/Game/Pace"] = {}, ["ServerScriptService/Game/Indoors"] = {} }
		local Economy = luau.load(source, { debugName = "Economy", environment = setmetatable({
			game = { GetService = function() return { Shared = under("ReplicatedStorage/Shared/") } end }, script = { Parent = under("ServerScriptService/Game/") },
			require = function(path) return own[path] or t.require(path) end,
		}, { __index = _G }) })()
		Bonus.Add("Passe", function() return 2 end)
		w.go(C.Settle - 2)
		local green = Economy.Snapshot(B)
		t.eq(green.Income, 2 * Formulas.FarmIncome(5), "sem a coroa: a máquina com o passe")
		w.go(5)
		t.eq(w.system.Holder(), B, "a coroa é dele, com as notas de ouro")
		local gold = Economy.Snapshot(B)
		t.check(math.abs(gold.Income - 1.1 * green.Income) < 1e-6, "a máquina imprime 1,1 vez: " .. gold.Income)
		t.check(math.abs(gold.Bonus.Farm - 2.2) < 1e-6, "e as telas mostram o que ela imprime agora")
		t.eq(gold.VaultCap, green.VaultCap, "o cofre é do mesmo tamanho: a hora de ouro acaba e nada encolhe")
		t.eq(Bonus.Pay(B, "Farm", 1000), 2000, "o cofre da noite, as malas, a senha e o baú pagam o de sempre")
		t.eq(gold.Bonus.Rob, 2, "o roubo também")
		Bonus.Add("Passe", function() return 1 end)
		local tick = string.match(source, "local function farmTick.-\nend\n") or ""
		t.check(string.find(tick, "nowOf(player, data) * Config.Economy.FarmTick", 1, true) ~= nil, "e é isso que cai no cofre a cada passo")
		local crown, tap = t.readFile("avenida/src/ServerScriptService/Game/Crown.luau"), t.readFile("avenida/src/ServerScriptService/Game/Tap.luau")
		t.check(string.find(crown, "Bonus.Add", 1, true) == nil, "a coroa não entra na conta do Bonus, que paga também os prêmios")
		t.check(string.find(tap, 'Registry.Bonus.Of(player, "Farm") * Registry.Crown.Times(player)', 1, true) ~= nil, "o gato puxa do que a máquina imprime de verdade")
	end

	-- onde ela entra no jogo --------------------------------------------------------------------------------------------------------------
	local function code(path)
		return t.readFile("avenida/src/" .. path)
	end
	local invasion = code("ServerScriptService/Game/Invasion.luau")
	local give = string.match(invasion, "local function giveBag.-\nend\n") or ""
	t.check(string.find(give, 'Crown = hook("Crown", "Mark", player, index)', 1, true) ~= nil, "a marca vai no registro do malote da invasão")
	local began = string.match(invasion, "local function onVaultBegan.-\nend\n") or ""
	t.check(string.find(began, 'hook("Crown", "Stuck", player, index)', 1, true) ~= nil, "e o aviso de quem ainda não pode levar sai quando ele começa a segurar o cofre")
	local carry = code("ServerScriptService/Game/Carry.luau")
	local deliver = string.match(carry, "local function deliver%(.-\nend\n") or ""
	local revenge, crown = string.find(deliver, "Registry.Revenge.OnDelivered", 1, true), string.find(deliver, "Registry.Crown.OnDelivered", 1, true)
	t.check(revenge ~= nil and crown ~= nil and crown > revenge, "na entrega, logo depois da vingança")
	t.check(string.find(deliver, "payload.crown", 1, true) ~= nil, "e vai no aviso da entrega")
	local main = code("ServerScriptService/Main.server.luau")
	local at, reset = string.find(main, 'table.insert(SYSTEMS, "Crown")', 1, true), string.find(main, 'table.insert(SYSTEMS, "Reset")', 1, true)
	t.check(at ~= nil and reset ~= nil and at < reset, "liga antes do Reset, que é o último")
	local data = code("ServerScriptService/Game/Data.luau")
	t.check(string.find(data, "Crown = { Took = 0, Seconds = 0, Gold = 0 }", 1, true) ~= nil, "o campo novo do save tem padrão")

	-- o desenho: o que a tela faz em cada instante do voo, a câmera de quem ganhou e a versão em peças simples
	do
		local L = Config.CrownLook
		t.check(L.Crouch + L.Settle < C.Fly - 1.5, "sobra tempo de voar entre o agachar e o assentar")
		local u0, s0, g0 = R.Fly(0)
		t.check(u0 == 0 and math.abs(s0 - 1) < 1e-6 and g0 == 0, "no começo ela está parada e inteira")
		local u1, s1, g1 = R.Fly(C.Fly)
		t.check(u1 == 1 and math.abs(s1 - 1) < 0.02 and g1 == 1, "no fim ela chegou, inteira")
		local last, lowest, highest, turn = 0, 1, 1, 0
		for i = 0, 300 do
			local u, s, g = R.Fly(C.Fly * i / 300)
			t.check(u >= last - 1e-9 and g >= turn - 1e-9, "ela nunca volta para trás")
			last, turn, lowest, highest = u, g, math.min(lowest, s), math.max(highest, s)
		end
		t.check(lowest >= 1 - L.Squash - 1e-6 and lowest < 1 - L.Squash * 0.8, "ela achata no salto e no pouso")
		t.check(highest <= 1 + L.Squash and highest > 1.05, "e estica um pouco no ar")

		-- os sete terrenos de verdade (raio 160): a câmera voa atrás dela e acaba na frente da casa, olhando para ela
		local places = {}
		for _, a in { 90, 120, 150, 180, 210, 240, 270 } do
			local x, z = math.cos(math.rad(a)), math.sin(math.rad(a))
			table.insert(places, { X = x * 170, Z = z * 170, Fx = -x, Fz = -z })
		end
		for i, a in places do
			for j, b in places do
				if i == j then
					continue
				end
				local from, to = { a.X, 13.6, a.Z }, { b.X, 24.5, b.Z }
				local before
				for n = 0, 180 do
					local at = C.Fly * n / 180
					local x, y, z, lx, ly, lz, lens = R.Chase(from, to, { b.Fx, b.Fz }, at)
					local u = R.Fly(at)
					local cx, cy, cz = R.Arc(from[1], from[2], from[3], to[1], to[2], to[3], u)
					local far = math.sqrt((x - cx) ^ 2 + (y - cy - 4) ^ 2 + (z - cz) ^ 2)
					t.check(far > 14 and far < 60, string.format("%d->%d em %.2f: a câmera a %.1f da coroa", i, j, at, far))
					t.check(y > 12, "a câmera nunca desce ao chão")
					t.check(lens >= 40 and lens <= 80, "lente de gente")
					-- a coroa fica no quadro: o ângulo entre o olhar e ela cabe na lente
					local ax, ay, az, bx, by, bz = lx - x, ly - y, lz - z, cx - x, cy + 4 - y, cz - z
					local dot = (ax * bx + ay * by + az * bz) / math.sqrt((ax * ax + ay * ay + az * az) * (bx * bx + by * by + bz * bz))
					t.check(math.deg(math.acos(math.clamp(dot, -1, 1))) < lens / 2 - 6, string.format("%d->%d em %.2f: a coroa está no quadro", i, j, at))
					if before then
						local jump = math.sqrt((x - before[1]) ^ 2 + (y - before[2]) ^ 2 + (z - before[3]) ^ 2)
						t.check(jump < 5, string.format("%d->%d: sem tranco na câmera (%.1f)", i, j, jump))
					end
					before = { x, y, z }
				end
				local x, _, z = R.Chase(from, to, { b.Fx, b.Fz }, C.Fly)
				t.check((x - to[1]) * b.Fx + (z - to[3]) * b.Fz > 25, "no fim ela está na frente da casa")
			end
		end

		-- no prédio (dono, 29/12): ela cresce com a altura, e a câmera do voo acaba mais longe, com ela inteira no quadro
		do
			local base, top = C.Seat[#C.Seat][3], 205
			t.eq(R.Size(base, 20), base, "prédio baixo: o tamanho de sempre")
			local last = 0
			for roof = 0, 260, 10 do
				local size = R.Size(base, roof)
				t.check(size >= last and size <= base * C.Tower.Most, "só cresce, até o teto")
				last = size
			end
			local big = R.Size(base, top) / base
			t.check(big > 1.8, "no mais alto de todos, quase o dobro ou mais (" .. big .. ")")
			for i, a in places do
				for j, b in places do
					if i ~= j then
						local from, to = { a.X, 13.6, a.Z }, { b.X, top, b.Z }
						local before
						for n = 0, 90 do
							local at = C.Fly * n / 90
							local x, y, z, lx, ly, lz, lens = R.Chase(from, to, { b.Fx, b.Fz }, at, big)
							local cx, cy, cz = R.Arc(from[1], from[2], from[3], to[1], to[2], to[3], R.Fly(at))
							local ax, ay, az, bx, by, bz = lx - x, ly - y, lz - z, cx - x, cy + 4 - y, cz - z
							local dot = (ax * bx + ay * by + az * bz) / math.sqrt((ax * ax + ay * ay + az * az) * (bx * bx + by * by + bz * bz))
							t.check(math.deg(math.acos(math.clamp(dot, -1, 1))) < lens / 2 - 6, string.format("prédio %d->%d em %.2f: a coroa está no quadro", i, j, at))
							if before then
								t.check(math.sqrt((x - before[1]) ^ 2 + (y - before[2]) ^ 2 + (z - before[3]) ^ 2) < 14, string.format("prédio %d->%d: sem tranco", i, j))
							end
							before = { x, y, z }
						end
						local x, y, z = R.Chase(from, to, { b.Fx, b.Fz }, C.Fly, big)
						local far = math.sqrt((x - to[1]) ^ 2 + (z - to[3]) ^ 2)
						t.check(far > 9.2 * base * big * 0.9 and far < 110, "no fim cabe inteira na tela (" .. far .. ")")
					end
				end
			end
		end

		-- a versão em peças simples: as medidas e os rótulos do modelo
		local Look = t.require("ReplicatedStorage/Shared/DisputeLook")
		for name, box in { CoroaAvenida = { 13, 9.2, 13 }, CoroaCabeca = { 2.1, 1.5, 2.1 } } do
			local pieces = Look.Get(name)
			t.check(pieces ~= nil and #pieces > 20 and #pieces < 80, name .. ": tem a reserva em peças")
			local seen, low, high = {}, math.huge, -math.huge
			for _, p in pieces do
				seen[p.Label] = true
				low, high = math.min(low, p.At[2] - p.Size[2] / 2), math.max(high, p.At[2] + math.max(p.Size[2], if p.Shape == "Cylinder" then 0 else 0) / 2)
				t.check(math.abs(p.At[1]) < box[1] / 2 and math.abs(p.At[3]) < box[3] / 2 and p.At[2] < box[2], name .. ": dentro da medida")
			end
			for _, label in { "Ouro", "Bola", "Onda", "Pedra", "Forro", "Mascara", "Olho" } do
				t.check(seen[label], name .. ": falta " .. label)
			end
		end
		t.check(Look.Get("NaoExiste") == nil, "nome desconhecido: nada")
		-- o giro escrito em X, Y e Z é o mesmo que virar em pé e depois deitar
		local g = Look.Turn(-90, 0)
		t.check(math.abs(g[2] + 90) < 1e-3, "só em pé: fica no Y")
	end
end
