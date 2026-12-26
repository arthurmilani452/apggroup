-- O chamar amigo: as contas (Shared/FriendRules) e o servidor (Game/Friends.Make) com um Roblox falso: quem é amigo de quem, o que cada um ganha a mais, quem
-- sai no meio da pergunta, o Roblox que não responde, e o prêmio do amigo novo, uma vez só para cada um.
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Rules = t.require("ReplicatedStorage/Shared/FriendRules")
	local MissionRules = t.require("ReplicatedStorage/Shared/MissionRules")
	local C = Config.Friends
	local STEPS = Config.Tutorial.Steps

	-- as contas
	t.eq(Rules.Percent(0), 0, "sozinho, nada")
	t.eq(Rules.Percent(1), 10, "um amigo")
	t.eq(Rules.Percent(3), 30, "três")
	t.eq(Rules.Percent(6), 30, "nunca passa de três")
	t.eq(Rules.Times(2), 1.2, "em quantas vezes")
	t.eq(Rules.Clean(nil).By, 0, "save vazio")
	t.eq(Rules.Clean({ By = "x", Paid = 1, N = 0 / 0, Total = -4 }).Total, 0, "save torto")
	local save = Rules.Clean(nil)
	t.eq(Rules.Came(save, 7, 7, true), false, "não se convida")
	t.eq(Rules.Came(save, 7, 0, true), false, "ninguém chamou")
	t.eq(Rules.Came(save, 7, nil, true), false, "o Roblox não diz nada")
	t.eq(Rules.Came(save, 7, 9, false), false, "quem já joga não é amigo novo")
	t.eq(Rules.Came(save, 7, 9, true), true, "veio pelo convite do 9")
	t.eq(Rules.Came(save, 7, 12, true), false, "quem chamou primeiro é que vale")
	t.eq(save.By, 9, "o 9")
	t.eq(Rules.Grew(save), true, "terminou a lição")
	t.eq(Rules.Grew(save), false, "uma vez só")
	t.eq(save.Owe, true, "falta o de quem chamou")
	local book = Rules.Clean(nil)
	for i = 1, C.PerDay do
		t.eq(Rules.Brought(book, 100), true, "amigo " .. i .. " do dia")
	end
	t.eq(Rules.Brought(book, 100), false, "passou dos do dia")
	t.eq(Rules.Brought(book, 101), true, "amanhã conta de novo")
	t.eq(book.Total, C.PerDay + 1, "na vida")
	t.eq(Rules.Seat({ Ids = {}, Can = false, Grown = true }), nil, "não pode convidar e está só: sem botão")
	t.eq(Rules.Seat({ Ids = { 5 }, Can = true, Grown = false }), nil, "na lição, nada na tela")
	t.eq(Rules.Seat({ Ids = {}, Can = true, Grown = true }).Face, nil, "só: o lugar vazio")
	local seat = Rules.Seat({ Ids = { 5, 8 }, Can = false, Grown = true })
	t.eq(seat.Face, 8, "o último que chegou")
	t.eq(seat.Percent, 20, "e quanto os dois dão")

	-- o servidor
	local warned = {}
	local Shared = setmetatable({}, { __index = function(_, name) return name end })
	local Friends = luau.load(t.readFile("avenida/src/ServerScriptService/Game/Friends.luau"), {
		debugName = "Friends",
		environment = setmetatable({
			script = { Parent = { Registry = "Registry" } },
			game = { GetService = function() return { Shared = Shared } end },
			require = function(name) return if name == "Registry" then {} else t.require("ReplicatedStorage/Shared/" .. name) end,
			warn = function(...) table.insert(warned, table.concat({ ... }, " ")) end,
		}, { __index = getfenv() }) :: any,
	})()

	local function world(): any
		local w: any = { now = 20000 * 86400 + 15 * 3600, waits = 0, sent = {}, pushes = 0, logs = {}, friends = {}, mute = 0 }
		w.sys = Friends.Make({
			Now = function() return w.now end,
			Wait = function() w.waits += 1; if w.onWait then w.onWait() end end,
			Id = function(p) return p.id end,
			Name = function(p) return p.name end,
			Profile = function(p) return p.profile end,
			Same = function(a, b)
				if w.mute > 0 then
					w.mute -= 1
					return nil
				end
				return w.friends[a.id .. "-" .. b.id] == true or w.friends[b.id .. "-" .. a.id] == true
			end,
			Invited = function(p) return p.by end,
			Ready = function(p) return p.ready ~= false end,
			Send = function(p, kind, data) table.insert(w.sent, { to = p.name, kind = kind, data = data }) end,
			Push = function() w.pushes += 1 end,
			Log = function(_, event, value) table.insert(w.logs, { event, value }) end,
		})
		function w.person(id: number, name: string, step: number, by: number?): any
			local data = { Tutorial = step, Looks = { Cookies = 0, Own = {}, On = "" }, Friends = { By = 0, Paid = false, Owe = false, Day = 0, N = 0, Total = 0 } }
			local p = { id = id, name = name, by = by, data = data, profile = { Data = data, CanSave = true, Final = false } }
			w.sys.OnAdded(p, function(fn, ...) fn(...) end)
			w.sys.OnLoaded(p)
			return p
		end
		return w
	end

	-- dois amigos e um desconhecido
	local w = world()
	w.friends["1-2"] = true
	local ana = w.person(1, "Ana", STEPS + 1)
	t.eq(w.sys.Times(ana, "Rob"), 1, "sozinha")
	local bia = w.person(2, "Bia", STEPS + 1)
	local ze = w.person(3, "Ze", STEPS + 1)
	t.eq(w.sys.Times(ana, "Rob"), 1.1, "a Ana ganha")
	t.eq(w.sys.Times(bia, "Rob"), 1.1, "a Bia também")
	t.eq(w.sys.Times(ze, "Rob"), 1, "o Zé não é amigo de ninguém")
	t.eq(w.sys.Times(ana, "Farm"), 1, "a máquina de dinheiro não muda")
	t.eq(#w.sent, 2, "só as duas ficam sabendo")
	t.eq(w.sent[1].kind, "FriendHere", "do amigo que chegou")
	t.check((w.sent[1].to == "Ana") == (w.sent[1].data.name == "Bia"), "cada uma vê o nome da outra")
	t.eq(w.sys.State(ana).Ids[1], 2, "o State leva quem é")
	t.eq(#w.sys.State(ze).Ids, 0, "e nada para o Zé")
	w.sys.OnAdded(ana, function() error("de novo não") end) -- o Init e o PlayerAdded podem achar a mesma pessoa
	local before = w.pushes
	w.sys.OnPlayerRemoving(bia)
	t.eq(w.sys.Times(ana, "Rob"), 1, "a Bia saiu: acabou")
	t.eq(w.pushes, before + 1, "e a tela da Ana muda")
	t.eq(w.sys.Count(bia), 0, "quem saiu não conta")

	-- mais de três amigos: conta até três
	do
		local q = world()
		local boss = q.person(10, "Chefe", STEPS + 1)
		for i = 11, 15 do
			q.friends["10-" .. i] = true
			q.person(i, "P" .. i, STEPS + 1)
		end
		t.eq(q.sys.Count(boss), 5, "cinco aqui")
		t.eq(q.sys.Times(boss, "Rob"), 1.3, "rendem como três")
	end

	-- o Roblox não responde: pergunta de novo, e desiste sem travar ninguém
	do
		local q = world()
		q.friends["1-2"] = true
		local a = q.person(1, "Ana", STEPS + 1)
		q.mute = 2
		q.person(2, "Bia", STEPS + 1)
		t.eq(q.waits, 2, "esperou duas vezes")
		t.eq(q.sys.Count(a), 1, "e soube")
		q.mute = 99
		q.friends["1-4"] = true
		q.person(4, "Edu", STEPS + 1)
		t.eq(q.waits, 2 + 2 * (C.Tries - 1), "desiste depois das tentativas (com a Ana e com a Bia)")
		t.eq(q.sys.Count(a), 1, "sem inventar amigo")
	end

	-- saiu no meio da pergunta
	do
		local q = world()
		q.friends["1-2"] = true
		local a = q.person(1, "Ana", STEPS + 1)
		q.mute = 1
		q.onWait = function() q.sys.OnPlayerRemoving(a) end
		local b = q.person(2, "Bia", STEPS + 1)
		t.eq(q.sys.Count(b), 0, "não fica amiga de quem já saiu")
		t.eq(#q.sent, 0, "nem avisa")
	end

	-- o amigo novo: Leo entra pelo convite da Ana, no meio da lição
	do
		local q = world()
		q.friends["1-5"] = true
		local a = q.person(1, "Ana", STEPS + 1)
		local leo = q.person(5, "Leo", 0, 1)
		t.eq(leo.data.Friends.By, 1, "anotado")
		table.clear(q.sent)
		q.sys.Tick({ a, leo })
		t.eq(#q.sent, 0, "ainda na lição: nada")
		t.eq(a.data.Looks.Cookies, 0, "nem para ela")
		leo.data.Tutorial = STEPS + 1
		q.sys.Tick({ a, leo })
		t.eq(leo.data.Looks.Cookies, C.Cookies, "o Leo ganha")
		t.eq(a.data.Looks.Cookies, C.Cookies, "a Ana ganha")
		t.eq(#q.sent, 2, "um aviso para cada um")
		t.eq(q.sent[1].data.name, "Ana", "quem chamou o Leo")
		t.eq(q.sent[1].data.host, false, "ele é o novo")
		t.eq(q.sent[2].data.name, "Leo", "quem ela trouxe")
		t.eq(q.sent[2].data.host, true, "ela é quem chamou")
		q.sys.Tick({ a, leo })
		q.sys.Tick({ a, leo })
		t.eq(leo.data.Looks.Cookies + a.data.Looks.Cookies, 2 * C.Cookies, "uma vez só")
		t.eq(a.data.Friends.Total, 1, "um amigo trazido na vida")
		-- volta outro dia pelo convite de outra pessoa: já não é novo
		leo.by = 3
		q.sys.OnLoaded(leo)
		t.eq(leo.data.Friends.By, 1, "continua sendo da Ana")
	end

	-- a Ana não está: o Leo ganha o dele, e o dela sai quando os dois se encontrarem
	do
		local q = world()
		local leo = q.person(5, "Leo", 0, 1)
		leo.data.Tutorial = STEPS + 1
		q.sys.Tick({ leo })
		t.eq(leo.data.Looks.Cookies, C.Cookies, "o dele")
		t.eq(leo.data.Friends.Owe, true, "falta o dela")
		local a = q.person(1, "Ana", STEPS + 1)
		a.profile.CanSave = false
		q.sys.Tick({ leo, a })
		t.eq(a.data.Looks.Cookies, 0, "sem poder salvar, espera")
		a.profile.CanSave = true
		q.sys.Tick({ leo, a })
		t.eq(a.data.Looks.Cookies, C.Cookies, "o dela")
		t.eq(leo.data.Friends.Owe, false, "e a conta fechou")
	end

	-- o limite do dia de quem chama: o quarto espera o dia seguinte; quem ainda está na própria lição não recebe
	do
		local q = world()
		local a = q.person(1, "Ana", STEPS + 1)
		local all = { a }
		for i = 1, C.PerDay + 1 do
			local new = q.person(50 + i, "N" .. i, 0, 1)
			new.data.Tutorial = STEPS + 1
			table.insert(all, new)
		end
		q.sys.Tick(all)
		t.eq(a.data.Looks.Cookies, C.Cookies * C.PerDay, "até " .. C.PerDay .. " por dia")
		q.now += 86400
		q.sys.Tick(all)
		t.eq(a.data.Looks.Cookies, C.Cookies * (C.PerDay + 1), "o que faltou, amanhã")
		t.eq(a.data.Friends.Day, MissionRules.Day(Config.Missions, q.now), "pelo dia de Brasília")
		local b = q.person(2, "Bia", 1)
		local x = q.person(70, "X", 0, 2)
		x.data.Tutorial = STEPS + 1
		q.sys.Tick({ b, x })
		t.eq(b.data.Looks.Cookies, 0, "a Bia ainda está na lição")
	end
	t.eq(#warned, 0, "nenhum aviso: " .. table.concat(warned, " | "))
end
