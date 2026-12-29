-- As quadrilhas no servidor (Game/Gangs) com DataStores falsos que imitam o do Roblox: o UpdateAsync roda de novo quando outra máquina grava no meio,
-- pode gravar e só depois dar erro (queda no meio) e pode estar fora do ar. Nada aqui encosta no DataStore de verdade.
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local Rules = t.require("ReplicatedStorage/Shared/GangRules")
	local C = Config.Gang
	local MONDAY = 1797811200 + 3 * 3600 -- 2026-12-21 00:00 de Brasília: começa a semana 2026-52
	local DAY = 86400

	local Shared = setmetatable({}, { __index = function(_, name) return name end })
	local Gangs = luau.load(t.readFile("avenida/src/ServerScriptService/Game/Gangs.luau"), {
		debugName = "Gangs",
		environment = setmetatable({
			script = { Parent = { Registry = "Registry" } },
			game = { GetService = function() return { Shared = Shared } end },
			require = function(name) return if name == "Registry" then {} else t.require("ReplicatedStorage/Shared/" .. name) end,
			warn = function() end,
		}, { __index = getfenv() }) :: any,
	})()

	local function deep(v: any): any
		if type(v) ~= "table" then
			return v
		end
		local out = {}
		for k, x in v do
			out[k] = deep(x)
		end
		return out
	end

	---------------------------------------------------------------------
	-- A nuvem: o que todas as máquinas compartilham
	---------------------------------------------------------------------
	local function cloud(): any
		local c: any = { data = {}, rev = {}, ordered = {}, down = false, now = MONDAY + 2 * DAY, calls = 0, saves = {} }
		-- c.between(key): roda entre a leitura e a gravação do UpdateAsync (outra máquina no meio); c.before(key) e c.after(key): podem dar erro
		-- antes de gravar ou depois de já ter gravado
		local function check(when: string, key: string)
			if c.down then
				error("DataStore fora do ar")
			end
			if c[when] then
				c[when](key)
			end
		end
		function c.Store(name)
			t.eq(name, "Quadrilhas_v1", "o nome do DataStore das fichas")
			local store = {}
			function store:GetAsync(key)
				c.calls += 1
				check("before", key)
				return deep(c.data[key])
			end
			function store:UpdateAsync(key, fn)
				c.calls += 1
				check("before", key)
				while true do
					local rev = c.rev[key] or 0
					local new = fn(deep(c.data[key]))
					local between = c.between
					if between then
						c.between = nil
						between(key)
					end
					if (c.rev[key] or 0) == rev then
						if new == nil then
							return if c.echo then deep(c.data[key]) else nil -- desistiu de gravar: com echo, volta a ficha velha em vez de nada
						end
						c.data[key], c.rev[key] = deep(new), rev + 1
						check("after", key)
						return deep(new)
					end
				end
			end
			return store
		end
		function c.Board(name)
			t.check(string.find(name, "^QuadrilhasSemana_v1_%d%d%d%d%-%d%d$") ~= nil, "o nome do placar da semana: " .. name)
			c.ordered[name] = c.ordered[name] or {}
			local rows = c.ordered[name]
			local store = {}
			function store:UpdateAsync(key, fn)
				check("before", key)
				local new = fn(rows[key])
				if new ~= nil then
					t.check(type(new) == "number" and new == math.floor(new) and new > 0, "o OrderedDataStore só aceita inteiro")
					rows[key] = new
				end
				return new
			end
			function store:GetSortedAsync(ascending, size, min)
				check("before", "")
				t.eq(ascending, false, "do maior para o menor")
				local list = {}
				for key, value in rows do
					if value >= min then
						table.insert(list, { key = key, value = value })
					end
				end
				table.sort(list, function(a, b) return a.value > b.value end)
				return { GetCurrentPage = function() return table.move(list, 1, math.min(size, #list), 1, {}) end }
			end
			return store
		end
		return c
	end

	---------------------------------------------------------------------
	-- Uma máquina (um servidor do jogo)
	---------------------------------------------------------------------
	local ids = 0
	local function server(c: any): any
		local s: any = { players = {}, sent = {}, marks = {}, pub = {}, queue = {}, saved = {}, logs = {} }
		s.sys = Gangs.Make({
			Store = c.Store, Board = c.Board,
			Now = function() return c.now end,
			Players = function() return s.players end,
			Profile = function(p) return p.profile end,
			NewId = function() ids += 1; return "bando" .. ids end,
			Allow = function() return s.deny ~= true end,
			Send = function(p, kind, data) table.insert(s.sent, { p = p, kind = kind, data = data }) end,
			Mark = function(p, id, look) s.marks[p.UserId] = if id then id .. "|" .. look else nil end,
			Pay = function(p, amount) return amount * (p.double or 1) end,
			Paid = function(p, money, list, leaving)
				p.got = p.got or {}
				for _, level in list do
					table.insert(p.got, { level = level, leaving = leaving })
				end
				p.money = (p.money or 0) + money
			end,
			Saved = function(p) c.saves[p.UserId] = deep(p.profile.Data) end,
			Log = function(p, event, value) table.insert(s.logs, event .. ":" .. value) end,
			Publish = function(name, value) s.pub[name] = value end,
			Wait = function() end,
			Later = function(fn) if s.hold then table.insert(s.queue, fn) else fn() end end,
			Warn = function() end,
		})
		function s.join(id: number, over: any?): any
			local data = c.saves[id] and deep(c.saves[id]) or { Wallet = 0, Farm = 5, Weapons = { Soco = 1 }, Stats = { Delivered = 9 }, Gang = { Id = "", Week = "", Points = 0, Took = 0, NoInvite = false } }
			for k, v in over or {} do
				data[k] = v
			end
			local p = { UserId = id, DisplayName = "P" .. id, profile = { Data = data, CanSave = true, Final = false } }
			table.insert(s.players, p)
			s.sys.OnLoaded(p)
			return p
		end
		function s.leave(p: any)
			s.sys.OnPlayerRemoving(p)
			c.saves[p.UserId] = deep(p.profile.Data) -- a última gravação do save, depois dos ganchos
			p.profile.Final = true
			table.remove(s.players, table.find(s.players, p) :: number)
		end
		function s.last(p: any, kind: string): any
			for i = #s.sent, 1, -1 do
				if s.sent[i].p == p and s.sent[i].kind == kind then
					return s.sent[i].data
				end
			end
			return nil
		end
		function s.count(p: any, kind: string): number
			local n = 0
			for _, one in s.sent do
				n += if one.p == p and one.kind == kind then 1 else 0
			end
			return n
		end
		function s.tick(seconds: number)
			c.now += seconds
			s.sys.Tick()
		end
		return s
	end
	local function levels(p: any): string
		local out = {}
		for _, one in p.got or {} do
			table.insert(out, tostring(one.level))
		end
		return table.concat(out, ",")
	end
	local INCOME = Formulas.FarmIncome(5)
	local function worth(level: number): number
		return Rules.Money(level, INCOME, 1)
	end
	-- monta um bando com estas pessoas (a primeira é quem monta) e devolve o id
	local function gang(s: any, people: { any }): string
		local ok, why = s.sys.Ask(people[1], "Create", "Bonde", "Pastel", "Pombo", 3)
		t.check(ok, "montou: " .. tostring(why))
		for i = 2, #people do
			s.sys.Ask(people[1], "Invite", people[i].UserId)
			ok, why = s.sys.Ask(people[i], "Answer", true, people[1].UserId)
			t.check(ok, "entrou: " .. tostring(why))
		end
		return people[1].profile.Data.Gang.Id
	end

	-- 1) montar
	do
		local c = cloud()
		local s = server(c)
		local ana = s.join(1, { Stats = { Delivered = 1 } })
		local ok, why, args = s.sys.Ask(ana, "Create", "Bonde", "Pastel", "Pombo", 3)
		t.eq(tostring(ok) .. ":" .. tostring(why) .. ":" .. tostring(args and args.n), "false:GANG_NEED:2", "só a partir da 3ª entrega")
		t.eq(s.last(ana, "GangState").Need, 2, "a tela sabe quantas faltam")
		ana.profile.Data.Stats.Delivered = 3
		s.sys.Delivered(ana, { Kind = "shop", ShopId = "Mercadinho" })
		t.eq(s.count(ana, "GangReady"), 1, "na 3ª entrega, o aviso de que já dá")
		for _, bad in { { "Palavrao", "Pastel", "Pombo", 3 }, { "Bonde", nil, "Pombo", 3 }, { "Bonde", "Pastel", "Pombo", 0 / 0 }, {} } do
			ok = s.sys.Ask(ana, "Create", bad[1], bad[2], bad[3], bad[4])
			t.eq(ok, false, "nome fora das listas não passa")
		end
		t.eq(next(c.data), nil, "e nada foi gravado")
		local id = gang(s, { ana })
		t.eq(c.data[id].Boss, 1, "quem monta manda")
		t.eq(s.marks[1], id .. "|Bonde,Pastel,Pombo,3", "os atributos para as telas")
		t.eq(c.saves[1].Gang.Id, id, "salvou logo")
		ok, why = s.sys.Ask(ana, "Create", "Turma", "Tatu", "Tatu", 1)
		t.eq(tostring(ok) .. ":" .. tostring(why), "false:GANG_ALREADY", "um bando por pessoa")
		-- fora do ar: nada muda e o jogo segue
		local bia = s.join(2)
		c.down = true
		ok, why = s.sys.Ask(bia, "Create", "Turma", "Tatu", "Tatu", 1)
		t.eq(tostring(ok) .. ":" .. tostring(why) .. ":" .. bia.profile.Data.Gang.Id, "false:GANG_BUSY:", "DataStore fora do ar: tente de novo")
		c.down = false
		-- gravou e caiu: a segunda tentativa acha a própria ficha
		local fails = 1
		c.after = function() if fails > 0 then fails -= 1; error("caiu depois de gravar") end end
		local other = gang(s, { bia })
		t.eq(#c.data[other].Members, 1, "uma pessoa só na ficha")
		t.eq(s.sys.Ask(ana, "Coisa"), false, "pedido que não existe")
		s.deny = true
		t.eq(s.sys.Ask(ana, "State"), false, "pedindo demais")
	end

	-- 2) convites: só o chefe, um a cada 30 s, velho não vale, desligado, bando cheio
	do
		local c = cloud()
		local s = server(c)
		local p = {}
		for i = 1, 8 do
			p[i] = s.join(i)
		end
		local id = gang(s, { p[1], p[2] })
		local function ask(who: any, ...: any): string
			local ok, why = s.sys.Ask(who, ...)
			return tostring(ok) .. ":" .. tostring(why)
		end
		t.eq(ask(p[2], "Invite", 3), "false:GANG_NOT_BOSS", "só o chefe chama")
		t.eq(ask(p[1], "Invite", 2), "false:GANG_HAS", "já tem bando")
		t.eq(ask(p[1], "Invite", 1), "false:GANG_LEFT_SERVER", "a si mesmo não")
		t.eq(ask(p[1], "Invite", 99), "false:GANG_LEFT_SERVER", "quem não está no servidor não")
		t.eq(ask(p[1], "Invite", 3), "true:nil", "chama")
		local card = s.last(p[3], "GangInvite")
		t.eq(card.Name .. ":" .. card.Look, "P1:Bonde,Pastel,Pombo,3", "o cartãozinho")
		t.eq(ask(p[1], "Invite", 3), "false:GANG_SOON", "no máximo um a cada 30 s por pessoa")
		t.eq(ask(p[3], "Answer", false, 1), "true:nil", "agora não")
		t.eq(ask(p[3], "Answer", true, 1), "false:GANG_OLD", "e o convite acabou")
		c.now += C.InviteEvery
		t.eq(ask(p[1], "Invite", 3), "true:nil", "depois de 30 s, pode de novo")
		c.now += C.InviteLife + 1
		t.eq(ask(p[3], "Answer", true, 1), "false:GANG_OLD", "convite velho não vale")
		t.eq(p[3].profile.Data.Gang.Id, "", "e ela não entrou")
		ask(p[4], "NoInvite", true)
		t.eq(ask(p[1], "Invite", 4), "false:GANG_NO_INVITE", "desligou os convites")
		ask(p[4], "NoInvite", false)
		t.eq(ask(p[1], "Invite", 4), "true:nil", "ligou de novo")
		-- o DataStore não respondeu na hora de aceitar: o convite continua valendo
		c.down = true
		t.eq(ask(p[4], "Answer", true, 1), "false:GANG_BUSY", "fora do ar")
		c.down = false
		t.eq(ask(p[4], "Answer", true, 1), "true:nil", "e tentou de novo")
		t.eq(s.last(p[1], "GangJoined").Name .. ":" .. #s.last(p[1], "GangJoined").Here, "P4:3", "a festa vai para o bando que está aqui")
		t.eq(s.count(p[5], "GangJoined"), 0, "e só para ele")
		-- cheio: dois convites para a última vaga, em duas máquinas
		for _, i in { 5, 6 } do
			ask(p[1], "Invite", i)
			t.eq(ask(p[i], "Answer", true, 1), "true:nil", "entra o " .. i)
		end
		ask(p[1], "Invite", 7)
		ask(p[1], "Invite", 8)
		t.eq(ask(p[7], "Answer", true, 1), "true:nil", "a sexta vaga")
		s.sys.Score(p[1], "Bank") -- pontos ainda por gravar: a recusa não pode dar por gravado o que não foi
		c.echo = true
		t.eq(ask(p[8], "Answer", true, 1), "false:GANG_FULL", "bando cheio")
		c.echo = nil
		t.eq(Rules.Of(c.data[id], Rules.Week(c.now)), 0, "a recusa não gravou nada")
		c.now += C.WriteEvery
		s.sys.Tick()
		t.eq(Rules.Of(c.data[id], Rules.Week(c.now)), 10, "e os pontos foram na gravação seguinte")
		t.eq(#c.data[id].Members .. ":" .. p[8].profile.Data.Gang.Id, "6:", "seis, e o sétimo ficou de fora")
		t.eq(ask(p[1], "Invite", 8), "false:GANG_FULL", "nem chama")
		-- membros não se batem nem se roubam
		t.eq(s.sys.Same(p[1], p[2]), true, "do mesmo bando")
		t.eq(s.sys.Same(1, p[2]), true, "pelo UserId também")
		t.eq(s.sys.Same(p[1], p[8]), false, "de fora")
		t.eq(s.sys.Same(p[8], s.join(9)), false, "dois sem bando não são um bando")
		-- o chefe tira alguém; quem não é chefe não tira
		t.eq(ask(p[2], "Kick", 5), "false:GANG_NOT_BOSS", "só o chefe tira")
		t.eq(ask(p[1], "Kick", 1), "false:GANG_BUSY", "nem a si mesmo")
		t.eq(ask(p[1], "Kick", 5), "true:nil", "tirou")
		t.eq(p[5].profile.Data.Gang.Id .. s.last(p[5], "GangOut").Why .. tostring(s.marks[5]), "GANG_KICKEDnil", "saiu na hora, com o aviso")
		-- o chefe sai: passa para o mais antigo, que recebe o aviso
		t.eq(ask(p[1], "Leave"), "true:nil", "o chefe sai")
		t.eq(c.data[id].Boss .. ":" .. s.count(p[2], "GangBoss"), "2:1", "o mais antigo manda")
		t.eq(ask(p[2], "Invite", 1), "true:nil", "e já chama gente")
		-- a pessoa sai do jogo enquanto a entrada dela é gravada: não sobra um lugar ocupado
		c.after = function() c.after = nil; s.leave(p[1]) end
		t.eq(ask(p[1], "Answer", true, 2), "false:GANG_BUSY", "saiu no meio")
		t.eq(Rules.Member(c.data[id], 1), nil, "ninguém fantasma no bando")
		-- acabou: um convite para um bando que não existe mais
		local solo = server(c)
		local a, b = solo.join(21), solo.join(22)
		gang(solo, { a })
		solo.sys.Ask(a, "Invite", 22)
		solo.sys.Ask(a, "Leave")
		local ok, why = solo.sys.Ask(b, "Answer", true, 21)
		t.eq(tostring(ok) .. ":" .. tostring(why), "false:GANG_GONE", "o bando acabou antes de ela aceitar")
		-- dois convites na mão, de dois bandos: entra no do cartão que ela tocou
		local two = server(c)
		local x, y, z = two.join(31), two.join(32), two.join(33)
		local first = gang(two, { x })
		gang(two, { y })
		two.sys.Ask(x, "Invite", 33)
		c.now += C.InviteEvery
		two.sys.Ask(y, "Invite", 33)
		t.eq(two.count(z, "GangInvite"), 2, "chegaram os dois")
		ok, why = two.sys.Ask(z, "Answer", true)
		t.eq(tostring(ok) .. ":" .. tostring(why), "false:GANG_OLD", "sem dizer de quem, não entra em nenhum")
		ok, why = two.sys.Ask(z, "Answer", true, 31)
		t.eq(tostring(ok) .. ":" .. tostring(z.profile.Data.Gang.Id == first), "true:true", "entrou no bando de quem ela aceitou")
		ok, why = two.sys.Ask(z, "Answer", true, 32)
		t.eq(tostring(ok) .. ":" .. tostring(z.profile.Data.Gang.Id == first), "false:true", "e o outro convite acabou junto")
	end

	-- 3) duas máquinas somando ao mesmo tempo: nenhum ponto se perde
	do
		local c = cloud()
		local s1, s2 = server(c), server(c)
		local ana, bia = s1.join(1), s1.join(2)
		local id = gang(s1, { ana, bia })
		s1.leave(bia)
		bia = s2.join(2)
		s1.sys.Score(ana, "Museum")
		s2.sys.Score(bia, "Bank")
		-- a gravação da máquina 2 entra bem no meio da gravação da máquina 1
		local crossed = false
		c.between = function() crossed = true; s2.sys.Tick() end
		c.now += C.WriteEvery
		s1.sys.Tick()
		t.check(crossed, "as duas gravaram ao mesmo tempo")
		t.eq(Rules.Of(c.data[id], "2026-52"), 16, "6 + 10: nada se perdeu")
		s2.tick(C.WriteEvery)
		t.eq(s2.sys.State(bia).Points .. ":" .. s1.sys.State(ana).Points, "16:16", "as duas telas veem a soma")
		-- gravou e caiu antes de responder: grava de novo e não conta duas vezes
		s1.sys.Score(ana, "Robot")
		local fails = 1
		c.after = function() if fails > 0 then fails -= 1; error("caiu depois de gravar") end end
		s1.tick(C.WriteEvery)
		s1.tick(C.WriteEvery)
		t.eq(Rules.Of(c.data[id], "2026-52"), 26, "queda no meio da gravação: nem a mais, nem a menos")
		-- fora do ar por uma hora: os pontos contam na tela e vão quando voltar
		c.after = nil
		c.down = true
		for _ = 1, 10 do
			s1.sys.Score(ana, "Shop", 5)
			s1.tick(C.WriteEvery)
		end
		t.eq(s1.sys.State(ana).Points .. ":" .. Rules.Of(c.data[id], "2026-52"), "76:26", "o jogo segue sem o DataStore")
		c.down = false
		s1.tick(C.WriteEvery)
		t.eq(Rules.Of(c.data[id], "2026-52"), 76, "e grava tudo quando ele volta")
		t.eq(c.ordered["QuadrilhasSemana_v1_2026-52"][id], 76, "o placar da semana também")
		-- dois servidores gravando o placar fora de ordem: fica o maior
		s2.tick(C.WriteEvery)
		t.eq(c.ordered["QuadrilhasSemana_v1_2026-52"][id], 76, "e nunca desce")
		-- a máquina caiu sem salvar a ficha, mas o save da pessoa já tinha os pontos: a próxima entrada conserta
		s1.sys.Score(ana, "Bank")
		c.saves[1] = deep(ana.profile.Data)
		local s3 = server(c)
		ana = s3.join(1)
		s3.tick(C.WriteEvery)
		t.eq(Rules.Of(c.data[id], "2026-52"), 86, "o save sabia mais que a ficha")
		-- e o contrário: a ficha gravou, o save não
		s3.sys.Score(ana, "Bank")
		s3.tick(C.WriteEvery)
		local s4 = server(c)
		ana = s4.join(1) -- volta com o save velho
		t.eq(ana.profile.Data.Gang.Points .. ":" .. s4.sys.State(ana).Points, "86:96", "a ficha sabia mais que o save")
		-- muita gente saindo na mesma hora (o servidor fechando): vai tudo
		s4.sys.Score(ana, "Bank")
		s4.sys.Close()
		t.eq(Rules.Of(c.data[id], "2026-52") .. ":" .. s4.sys.Pending(), "106:0", "o fechamento manda o que falta")
	end

	-- ela entrou no bando em outra máquina e chegou aqui antes da próxima leitura: a cópia velha daqui não tira ninguém
	do
		local c = cloud()
		local s1, s2 = server(c), server(c)
		local ana, bia, cid, dado = s1.join(1), s1.join(2), s1.join(3), s1.join(4)
		local id = gang(s1, { ana, bia })
		s1.leave(bia)
		bia = s2.join(2) -- a máquina 2 leu a ficha com duas pessoas
		for _, p in { cid, dado } do
			s1.sys.Ask(ana, "Invite", p.UserId)
			s1.sys.Ask(p, "Answer", true, 1)
			s1.leave(p)
		end
		c.now += 5 -- o caminho até a outra máquina
		s2.hold = true -- a leitura da chegada ainda não voltou
		cid, dado = s2.join(3), s2.join(4)
		s2.sys.Score(bia, "Bank") -- e alguém entrega bem nessa hora
		t.eq(cid.profile.Data.Gang.Id .. ":" .. s2.count(cid, "GangOut"), id .. ":0", "quem acabou de chegar continua no bando")
		t.eq(tostring((s2.sys.Ask(dado, "Leave"))) .. ":" .. tostring(Rules.Member(c.data[id], 4)), "true:nil", "sair nessa hora tira ela da ficha também")
		s2.hold = false
		for _, fn in s2.queue do
			fn()
		end
		t.eq(#s2.sys.State(cid).Members .. ":" .. cid.profile.Data.Gang.Id .. ":" .. dado.profile.Data.Gang.Id, "3:" .. id .. ":", "a leitura chegou: os três")
		-- com o DataStore fora do ar na chegada, a mesma coisa: ninguém sai de um bando por falta de resposta
		s1.sys.Ask(ana, "Invite", s1.join(5).UserId)
		local edu = s1.players[#s1.players]
		s1.sys.Ask(edu, "Answer", true, 1)
		s1.leave(edu)
		c.now += 5
		c.down = true
		edu = s2.join(5)
		s2.sys.Score(bia, "Shop", 1)
		c.down = false
		t.eq(edu.profile.Data.Gang.Id .. ":" .. s2.count(edu, "GangOut"), id .. ":0", "sem resposta, fica no bando")
		-- e quem o chefe tirou enquanto estava fora sai de verdade, na leitura da chegada
		s2.leave(edu)
		s1.tick(C.WriteEvery)
		s1.sys.Ask(ana, "Kick", 5)
		c.now += 5
		edu = s2.join(5)
		t.eq(edu.profile.Data.Gang.Id .. ":" .. s2.count(edu, "GangOut"), ":1", "tirado enquanto estava fora")
	end

	-- 4) os baús: cada um paga uma vez por pessoa, na hora para quem joga e na volta para quem estava fora
	do
		local c = cloud()
		local s = server(c)
		local ana, bia, cid = s.join(1), s.join(2), s.join(3)
		bia.double = 2
		local id = gang(s, { ana, bia, cid })
		s.sys.Score(cid, "Shop", 4) -- 4 pontos: ainda não ganha do baú
		s.leave(cid)
		s.sys.Score(bia, "Bank")
		s.sys.Score(ana, "Museum")
		t.eq(s.count(ana, "GangNear"), 1, "faltam 5: o avisinho")
		t.eq(s.last(ana, "GangNear").Left, 5, "com o número certo")
		s.sys.Score(ana, "Shop", 1)
		t.eq(s.count(ana, "GangNear"), 1, "uma vez só por baú")
		t.eq(levels(ana) .. "|" .. levels(bia), "|", "com 21, ainda fechado")
		s.sys.Score(ana, "Vault") -- um tipo que não existe não vale nada
		s.sys.Score(ana, "Shop", 4)
		t.eq(levels(ana) .. "|" .. levels(bia), "1|1", "25: abre na hora para quem está jogando")
		t.eq(ana.profile.Data.Wallet .. ":" .. bia.profile.Data.Wallet, worth(1) .. ":" .. 2 * worth(1), "os minutos da máquina de cada um, com o bônus de cada um")
		t.eq(s.last(ana, "GangChest").Level .. ":" .. s.last(ana, "GangChest").Next, "1:70", "a cena, com a próxima meta")
		for _ = 1, 20 do
			s.tick(C.WriteEvery)
			s.sys.Ask(ana, "State")
		end
		t.eq(levels(ana), "1", "e nunca de novo")
		-- o golpe que passa de dois baús de uma vez
		c.data[id].By["2"] += 120
		c.rev[id] += 1
		s.tick(C.WriteEvery)
		t.eq(levels(ana) .. ":" .. s.last(ana, "GangChest").Count, "1,2:1", "145: o segundo")
		s.sys.Score(ana, "Bank")
		t.eq(levels(ana), "1,2,3", "155: o terceiro")
		-- quem estava fora: com 4 pontos nada; faz mais um e ganha os três de uma vez
		cid = s.join(3)
		t.eq(levels(cid), "", "com 4 pontos seus, os baús esperam")
		t.eq(s.sys.State(cid).Mine .. ":" .. s.sys.State(cid).Points, "4:155", "a tela mostra os dois números")
		s.sys.Score(cid, "Shop", 1)
		t.eq(levels(cid) .. ":" .. s.last(cid, "GangChest").Count, "1,2,3:3", "com 5, uma cena só com os três")
		t.eq(cid.profile.Data.Wallet, worth(1) + worth(2) + worth(3), "e o dinheiro dos três")
		-- sai e entra em outro bando na mesma semana: os baús já pegos não pagam de novo
		s.sys.Ask(cid, "Leave")
		t.eq(cid.profile.Data.Gang.Id .. ":" .. cid.profile.Data.Gang.Took, ":3", "o Took fica")
		t.eq(Rules.Of(c.data[id], "2026-52"), 156, "e o que ela fez continua no bando")
		local dan = s.join(4)
		local other = gang(s, { dan, cid })
		c.data[other].By["4"] = 445
		c.rev[other] += 1
		s.tick(C.WriteEvery)
		local before = cid.profile.Data.Wallet
		s.sys.Score(cid, "Shop", 5)
		t.eq(cid.profile.Data.Wallet - before, worth(4) + worth(5), "no outro bando, só o 4 e o 5")
		-- volta para o primeiro: os pontos dela lá estavam guardados
		s.sys.Ask(cid, "Leave")
		c.now += C.InviteEvery
		s.sys.Ask(ana, "Invite", 3)
		s.sys.Ask(cid, "Answer", true, 1)
		t.eq(cid.profile.Data.Gang.Points .. ":" .. levels(cid), "5:1,2,3,4,5", "sem ganhar nada de novo")
	end

	-- 5) a semana vira com baú por pegar
	do
		local c = cloud()
		local s1, s2 = server(c), server(c)
		local ana, bia = s1.join(1), s1.join(2)
		local id = gang(s1, { ana, bia })
		s1.leave(bia)
		bia = s2.join(2)
		s1.sys.Score(ana, "Bank")
		s1.sys.Score(ana, "Bank") -- 20
		s1.tick(C.WriteEvery)
		-- domingo, 23:59:50: a outra máquina faz os últimos pontos e ainda não gravou
		c.now = MONDAY + 7 * DAY - 10
		s1.sys.Tick()
		s2.sys.Tick()
		s2.sys.Score(bia, "Museum")
		t.eq(levels(bia), "1", "na máquina dela, abriu")
		-- segunda, 00:00:05: a máquina da ana ainda não sabe
		c.now = MONDAY + 7 * DAY + 5
		s1.sys.Tick()
		t.eq(s1.sys.State(ana).Points .. ":" .. levels(ana), "0:", "a barra recomeça, e o baú de ontem espera a ficha")
		s1.sys.Score(ana, "Museum") -- já joga a semana nova
		t.eq(s1.sys.State(ana).Points, 6, "os pontos de segunda contam na hora")
		s2.tick(60)
		s1.tick(20)
		s1.tick(C.WriteEvery)
		t.eq(levels(ana), "1", "e o baú da semana passada chegou")
		t.eq(ana.profile.Data.Gang.Week .. ":" .. ana.profile.Data.Gang.Points .. ":" .. ana.profile.Data.Gang.Took, "2026-53:6:0", "o save já é o da semana nova, com os pontos dela")
		s1.tick(C.WriteEvery)
		t.eq(Rules.Of(c.data[id], "2026-53") .. ":" .. Rules.Of(c.data[id], "2026-52"), "6:26", "cada ponto na sua semana")
		t.eq(c.ordered["QuadrilhasSemana_v1_2026-52"][id] .. ":" .. c.ordered["QuadrilhasSemana_v1_2026-53"][id], "26:6", "e em cada placar")
		t.eq(s1.pub.Crown, id, "a melhor da semana passada leva a coroa")
		t.eq(s1.sys.State(ana).Crown, true, "e a tela sabe")
		t.eq(s1.pub.Gangs[1].Id .. ":" .. s1.pub.Gangs[1].Value, id .. ":6", "o painel já é o da semana nova")
	end
	do -- quem ficou fora volta só na semana seguinte; duas semanas depois já era
		local c = cloud()
		local s = server(c)
		local ana, bia, cid = s.join(1), s.join(2), s.join(3)
		gang(s, { ana, bia, cid })
		s.sys.Score(bia, "Museum")
		s.sys.Score(cid, "Museum")
		s.tick(C.WriteEvery)
		s.leave(bia)
		s.leave(cid)
		for _ = 1, 7 do
			s.sys.Score(ana, "Bank") -- 82: dois baús
		end
		s.tick(C.WriteEvery)
		t.eq(levels(ana), "1,2", "ela pegou os dois na hora")
		c.now = MONDAY + 9 * DAY
		s.sys.Tick()
		bia = s.join(2)
		t.eq(levels(bia) .. ":" .. (s.last(bia, "GangChest") or {}).Count, "1,2:2", "na semana seguinte os dois baús estavam esperando")
		t.eq(bia.profile.Data.Wallet, worth(1) + worth(2), "com o dinheiro certo")
		c.now = MONDAY + 15 * DAY
		s.sys.Tick()
		cid = s.join(3)
		s.tick(C.WriteEvery)
		t.eq(levels(cid), "", "duas semanas depois já era")
	end
	do -- sai do jogo nos segundos da virada: o baú fica para a próxima entrada, e os pontos novos também
		local c = cloud()
		local s = server(c)
		local ana, bia = s.join(1), s.join(2)
		local id = gang(s, { ana, bia })
		s.sys.Score(ana, "Museum")
		s.sys.Score(bia, "Bank")
		s.sys.Score(bia, "Museum") -- 22
		s.tick(C.WriteEvery)
		c.now = MONDAY + 7 * DAY - 5
		s.sys.Tick()
		c.data[id].By["9"] = 5 -- outra máquina levou o bando a 27 no último segundo
		c.rev[id] += 1
		c.now = MONDAY + 7 * DAY + 3
		s.sys.Score(ana, "Bank")
		s.leave(ana)
		t.eq(ana.profile.Data.Gang.Week .. levels(ana), "2026-52", "saiu na virada: o save fica como estava")
		c.now += 3600
		ana = s.join(1)
		t.eq(levels(ana) .. ":" .. ana.profile.Data.Gang.Week .. ":" .. ana.profile.Data.Gang.Points, "1:2026-53:10", "voltou: o baú de ontem e os pontos de hoje")
		t.eq(levels(bia), "1", "quem ficou jogando também recebeu, depois da espera")
		-- quem foi tirado enquanto estava fora ainda recebe o que ajudou a abrir
		s.sys.Score(bia, "Museum") -- 16 na semana nova
		s.leave(bia)
		s.sys.Score(ana, "Bank") -- 26: abriu com ela fora
		s.leave(ana)
		local d = c.data[id]
		Rules.Leave(d, 2)
		c.rev[id] += 1
		bia = s.join(2)
		t.eq(bia.profile.Data.Gang.Id .. s.last(bia, "GangOut").Why, "GANG_KICKED", "tirado enquanto estava fora")
		t.eq(levels(bia), "1", "e o baú que ela ajudou a abrir foi pago antes de sair")
	end

	-- 6) o save que não pode receber: nada acontece e nada quebra
	do
		local c = cloud()
		local s = server(c)
		local ana, bia = s.join(1), s.join(2)
		gang(s, { ana, bia })
		bia.profile.CanSave = false
		t.eq(s.sys.Score(bia, "Bank"), 0, "sem save carregado não pontua")
		t.eq(s.sys.State(bia), nil, "nem tem tela")
		bia.profile.CanSave = true
		ana.profile.Final = true
		s.sys.Score(bia, "Bank")
		s.sys.Score(bia, "Bank")
		s.sys.Score(bia, "Bank")
		t.eq(levels(ana) .. "|" .. levels(bia), "|1", "quem já foi salvo pela última vez não recebe (o baú espera por ela)")
		-- uma ficha que este servidor não sabe ler nunca é apagada, nem tira ninguém
		local id = bia.profile.Data.Gang.Id
		local kept = c.data[id]
		c.data[id] = { Id = id, Look = "de outra versão" }
		s.sys.Score(bia, "Bank")
		s.tick(C.WriteEvery)
		t.eq(c.data[id].Look .. ":" .. bia.profile.Data.Gang.Id, "de outra versão:" .. id, "fica como está")
		c.data[id] = kept
		s.tick(C.WriteEvery)
		t.eq(c.data[id].By["2"], 40, "e os pontos vão quando dá")
		-- a ficha sumiu de vez: a pessoa fica livre, com o aviso
		c.data[id] = nil
		s.tick(C.WriteEvery)
		t.eq(bia.profile.Data.Gang.Id .. s.last(bia, "GangOut").Why, "GANG_OVER", "o bando acabou")
	end

	-- 7) o placar: bandos de outros servidores, o lugar de cada um e o décimo primeiro
	do
		local c = cloud()
		local far = server(c)
		for i = 1, 11 do
			local p = far.join(100 + i)
			gang(far, { p })
			for _ = 1, i do
				far.sys.Score(p, "Museum")
			end
		end
		far.tick(C.WriteEvery)
		local s = server(c)
		local ana = s.join(1)
		gang(s, { ana })
		s.sys.Tick()
		t.eq(#s.pub.Gangs, C.Top, "dez linhas")
		t.eq(s.pub.Gangs[1].Value .. ":" .. s.pub.Gangs[1].Look, "66:Bonde,Pastel,Pombo,3", "a primeira, com o nome lido da ficha dela")
		local state = s.sys.State(ana)
		t.eq(tostring(state.Place) .. ":" .. state.Short, "nil:13", "faltam 13 para passar a décima (12)")
		s.sys.Score(ana, "Bank")
		s.sys.Score(ana, "Bank")
		t.eq(s.sys.State(ana).Place, 9, "20: entre a de 24 e a de 18")
		t.eq(s.pub.Gangs[9].Value, 20, "e o painel daqui já mostra")
		t.eq(s.pub.GangsHere[s.pub.Gangs[9].Id], 20, "e os pontos dos bandos daqui vão à parte, para a linha VOCÊ")
		c.down = true
		s.tick(C.ReadEvery)
		t.eq(#s.pub.Gangs, C.Top, "o placar não respondeu: fica a última leitura")
	end

	-- 8) a bagunça: 6 pessoas trocando de máquina a toda hora. No fim, a soma é exata e cada baú foi pago uma vez só
	local seed = 7
	local function rand(n: number): number
		seed = (seed * 1103515245 + 12345) % 2147483648
		return seed // 65536 % n + 1
	end
	local KINDS = { "Museum", "Bank", "Armored", "Invasion" }
	-- `calm`: sem erro de DataStore, os servidores dão a volta a cada minuto e a hora passa pela virada da semana: a conta dos baús é exata.
	-- Sem ele: erros antes e depois de gravar, gravações cruzadas e servidores que demoram horas
	local function mess(round: number, calm: boolean)
		local what = (if calm then "virada " else "bagunça ") .. round
		local c = cloud()
		c.now = MONDAY + 7 * DAY - (if calm then 1800 else rand(6) * DAY)
		local servers = { server(c), server(c), server(c) }
		local where: { [number]: any } = {}
		local first = {}
		for i = 1, 6 do
			first[i] = servers[1].join(i)
			where[i] = { s = servers[1], p = first[i] }
		end
		local id = gang(servers[1], first)
		local made: { [string]: { [string]: number } } = {} -- semana -> pessoa -> os pontos que contaram de verdade
		local paid: { [string]: number } = {} -- "pessoa:nível" -> quantas vezes
		local spree = 0
		if not calm then
			c.before = function() if spree == 1 then spree = 0; error("não respondeu") end end
			c.after = function() if spree == 2 then spree = 0; error("gravou e caiu") end end
		end
		local function collect(i: number)
			for _, got in where[i].p.got or {} do
				paid[i .. ":" .. got.level] = (paid[i .. ":" .. got.level] or 0) + 1
			end
			where[i].p.got = nil
		end
		for step = 1, if calm then 240 else 400 do
			local i = rand(6)
			local one = where[i]
			local dice = rand(10)
			spree = rand(4)
			if dice <= 5 then
				local week = Rules.Week(c.now)
				made[week] = made[week] or {}
				made[week][tostring(i)] = (made[week][tostring(i)] or 0) + one.s.sys.Score(one.p, KINDS[rand(#KINDS)])
			elseif dice <= 7 then -- troca de servidor (sai, salva e entra em outro)
				one.s.leave(one.p)
				collect(i)
				one.s = servers[rand(3)]
				one.p = one.s.join(i)
			elseif not calm and dice == 8 then
				c.between = function() servers[rand(3)].sys.Tick() end
				servers[rand(3)].sys.Tick()
				c.between = nil
			elseif not calm then
				c.now += rand(21600)
				servers[rand(3)].sys.Tick()
			end
			if calm and step % 4 == 0 then
				c.now += 60
				for _, s in servers do
					s.sys.Tick()
				end
			end
			for k = 1, 6 do
				collect(k)
			end
		end
		c.before, c.after, c.between = nil, nil, nil
		for _ = 1, 4 do
			c.now += C.WriteEvery
			for _, s in servers do
				s.sys.Tick()
			end
		end
		local record = Rules.Clean(c.data[id])
		for _, week in { record.Week, record.Last.Week } do
			t.eq(Rules.Of(record, week), Rules.Total(made[week]), what .. ": a soma da semana " .. week)
		end
		for i = 1, 6 do
			collect(i)
			local money = 0
			for level = 1, #C.Chest do
				money += (paid[i .. ":" .. level] or 0) * worth(level)
			end
			t.eq(where[i].p.profile.Data.Wallet, money, what .. ": a carteira da pessoa " .. i .. " é a soma dos baús dela, sem um centavo a mais")
			for level = 1, #C.Chest do
				local due = 0
				for _, by in made do
					due += if (by[tostring(i)] or 0) >= C.MinPoints and Rules.Level(Rules.Total(by)) >= level then 1 else 0
				end
				local n = paid[i .. ":" .. level] or 0
				if calm then
					t.eq(n, due, what .. ": pessoa " .. i .. ", baú " .. level)
				else
					t.check(n <= due, what .. ": pessoa " .. i .. ", baú " .. level .. " pagou " .. n .. " de " .. due)
				end
			end
		end
		return made
	end
	local turned = 0
	for round = 1, 12 do
		local weeks = 0
		for _ in mess(round, true) do
			weeks += 1
		end
		turned += if weeks == 2 then 1 else 0
		mess(round, false)
	end
	t.eq(turned, 12, "as rodadas passaram mesmo pela virada")

	-- 9) os ganchos: quem chama e onde
	local function code(name: string): string
		return t.readFile("avenida/src/ServerScriptService/Game/" .. name .. ".luau")
	end
	local function count(text: string, piece: string): number
		return select(2, string.gsub(text, piece, ""))
	end
	t.eq(count(code("Carry"), "Registry%.Gangs%.Delivered"), 1, "Carry: a entrega, uma vez")
	t.eq(count(code("Armored"), "Registry%.Gangs%.Score%(player, \"Armored\"%)"), 1, "o carro-forte que estourou")
	t.eq(count(code("Combat"), "Registry%.Gangs%.Same%(attacker, victim%)"), 1, "ninguém bate em quem é do bando")
	t.eq(count(code("Invasion"), "Registry%.Gangs%.Same%(player, st%.owner%)"), 1, "nem invade")
	t.eq(count(code("Invasion"), "friend%(player, st%)"), 2, "o portão e o cofre (blockedBy) e a porta")
	t.eq(count(code("Home"), "Registry%.Gangs%.Same"), 1, "nem pela porta da rua")
	local main = t.readFile("avenida/src/ServerScriptService/Main.server.luau")
	t.check((string.find(main, 'table.insert(SYSTEMS, "Gangs")', 1, true) or 0) > (string.find(main, '"Economy", "Ranking"', 1, true) or math.huge), "o Main liga as quadrilhas depois do Ranking")
	t.eq(count(main, "Registry%.Gangs%.OnLoaded%(player%)"), 1, "e avisa quando o save chega")
	-- o save antigo ganha o campo; o de quem já tem um bando não muda
	local text = code("Data")
	local function piece(name: string): string
		return string.match(text, "\n(local function " .. name .. "%(.-\nend\n)") or ""
	end
	local reconcile = luau.load(piece("defaultData") .. piece("fill") .. "return function(data) fill(data, defaultData()) return data end")()
	local old = reconcile({ Wallet = 700 })
	t.eq(old.Gang.Id .. ":" .. old.Gang.Week .. ":" .. old.Gang.Points .. ":" .. old.Gang.Took .. ":" .. tostring(old.Gang.NoInvite), "::0:0:false", "o save de antes das quadrilhas")
	t.eq(reconcile({ Gang = { Id = "x", Week = "2026-52", Points = 9, Took = 1, NoInvite = true } }).Gang.Points, 9, "o de quem já tem bando")

	---------------------------------------------------------------------
	-- No Studio: o save que abre é o de verdade, e a quadrilha é um ensaio na memória
	---------------------------------------------------------------------
	local touched, sent, saves = 0, {}, 0
	local mine = { Id = "de-verdade", Week = Rules.Week(MONDAY + 2 * DAY), Points = 12, Took = 1, NoInvite = true }
	local before = deep(mine)
	local profile = { CanSave = false, Final = false, Data = { Gang = mine, Stats = { Delivered = 9 }, Farm = 5, Weapons = {}, Wallet = 0 } } -- sem acesso à API, o Studio não salva
	local me = { UserId = -1, DisplayName = "Player1", SetAttribute = function(self: any, name: string, value: any) self[name] = value end }
	local services: any = {
		ReplicatedStorage = { Shared = Shared, FindFirstChild = function() return nil end },
		RunService = { IsStudio = function() return true end },
		HttpService = { GenerateGUID = function() return "ensaio" end },
		Players = { GetPlayers = function() return { me } end },
	}
	local remote: any = {}
	local Rehearsal = luau.load(t.readFile("avenida/src/ServerScriptService/Game/Gangs.luau"), {
		debugName = "GangsStudio",
		environment = setmetatable({
			script = { Parent = { Registry = "Registry" } },
			game = {
				GetService = function(_, name)
					touched += if name == "DataStoreService" then 1 else 0
					return services[name] or error("o Studio pediu o " .. name)
				end,
				BindToClose = function() end,
			},
			task = { spawn = function() end, wait = function() end, defer = function(fn) fn() end },
			os = { time = function() return MONDAY + 2 * DAY end, clock = os.clock },
			require = function(name)
				return if name == "Registry" then {
					Data = { Get = function() return profile end, Save = function() saves += 1 end },
					RateLimit = { Allow = function() return true end },
					Remotes = { Gangs = remote, Event = { FireClient = function(_, _, kind) table.insert(sent, kind) end } },
				} else t.require("ReplicatedStorage/Shared/" .. name)
			end,
			warn = function(...) error(table.concat({ ... }, " ")) end,
			print = function() end,
		}, { __index = getfenv() }) :: any,
	})()
	Rehearsal.Init()
	Rehearsal.OnLoaded(me)
	t.eq(Rehearsal.State(me).Id, nil, "Studio: o bando de verdade não aparece no ensaio")
	local made, why, _, state = remote.OnServerInvoke(me, "Create", C.First[1], C.Second[1], C.Emblems[1], 1)
	t.eq(made and state.Id, "ensaio", "Studio: dá para montar um bando mesmo sem DataStore " .. tostring(why))
	t.eq(Rehearsal.Score(me, "Bank"), 10, "Studio: os pontos contam")
	t.eq(Rehearsal.State(me).Points .. ":" .. tostring(Rehearsal.State(me).Place), "10:1", "Studio: e o lugar no placar")
	for _ = 1, 2 do
		Rehearsal.Score(me, "Bank")
	end
	t.check(table.find(sent, "GangChest") ~= nil and profile.Data.Wallet > 0, "Studio: o baú de 25 abre na hora")
	remote.OnServerInvoke(me, "Leave")
	Rehearsal.OnPlayerRemoving(me)
	t.eq(me.Gang, nil, "Studio: saiu do bando do ensaio")
	for key, value in before do
		t.eq(mine[key], value, "Studio: o bando de verdade continua no save, igual: " .. key)
	end
	t.eq(touched, 0, "Studio: nenhum DataStore foi aberto")
end
