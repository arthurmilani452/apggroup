--[[
	O PAINEL DO DONO: as contas (Shared/AdminRules) e o servidor (Game/Admin) com um Roblox de mentira: o filtro, o banimento, o aviso entre servidores e a
	DataStore são dublês que anotam o que receberam. O VIP de presente passa pelo Game/Store de verdade. Nada aqui fala com o Roblox.
]]
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local Rules = t.require("ReplicatedStorage/Shared/AdminRules")
	local Admin = t.require("ServerScriptService/Game/Admin")
	local Store = t.require("ServerScriptService/Game/Store")
	local A = Rules.Numbers
	Admin.Warn, Store.Warn = function() end, function() end

	---------------------------------------------------------------- as contas
	t.eq(Rules.Clean("  oi   gente \n tudo bem?\t"), "oi gente tudo bem?", "o recado vira uma linha só, aparada")
	t.eq(select(2, Rules.Clean("   \n ")), "ADM_SAY_EMPTY", "vazio")
	t.eq(select(2, Rules.Clean(nil)), "ADM_SAY_EMPTY", "nem texto é")
	t.eq(Rules.Clean(string.rep("ã", A.MaxChars)), string.rep("ã", A.MaxChars), "o limite conta letras, não bytes")
	t.eq(select(2, Rules.Clean(string.rep("ã", A.MaxChars + 1))), "ADM_SAY_LONG", "passou de uma letra")
	t.eq(select(2, Rules.Clean(string.rep(" ", 1e5))), "ADM_SAY_LONG", "um texto enorme nem é aparado")
	t.eq(select(2, Rules.Clean("oi \255\254")), "ADM_SAY_LONG", "bytes que não são texto")
	t.check(Rules.Same("oi", "oi") and not Rules.Same("oi seu feio", "oi seu ####") and not Rules.Same("oi", nil) and not Rules.Same("oi", ""), "só o texto inteiro passa")
	for text, name in { [" @Maria_99 "] = "Maria_99", Ze1 = "Ze1", ["@abc"] = "abc" } do
		t.eq(Rules.Name(text), name, "o nome digitado: " .. text)
	end
	for _, text in { "", "ab", "tem espaço", "João", "a-b-c", string.rep("a", 21), string.rep(" ", 1e4), 12, "@@abc" } do
		t.eq(Rules.Name(text), nil, "não é nome de conta: " .. string.sub(tostring(text), 1, 20))
	end
	for _, id in { 0, -1, 1.5, 0 / 0, math.huge, "10", 2 ^ 60 } do
		t.eq(Rules.Id(id), nil, "não é conta: " .. tostring(id))
	end
	for span, seconds in { Hour = 3600, Day = 86400, Week = 604800, Forever = -1 } do
		t.eq(Rules.Seconds(span), seconds, "o tempo: " .. span)
	end
	t.eq(#Rules.Spans, 4, "quatro tempos")
	t.eq(Rules.Seconds("Ano"), nil, "tempo que não existe")
	t.eq(Rules.Ban(5, "Ano", "Rude"), nil, "sem tempo não bane")
	t.eq(Rules.Ban(5, "Day", "porque eu quis"), nil, "motivo digitado não entra")
	t.eq(Rules.Ban(0, "Day", "Rude"), nil, "sem conta não bane")
	for _, reason in Rules.Reasons do
		local ban = Rules.Ban(5, "Week", reason)
		t.eq(ban.UserIds[1] .. "," .. #ban.UserIds .. "," .. tostring(ban.ApplyToUniverse) .. "," .. ban.Duration, "5,1,true,604800", "o pedido do BanAsync: " .. reason)
		t.eq(ban.DisplayReason, Strings.pt["ADM_BAN_" .. reason] .. " / " .. Strings.en["ADM_BAN_" .. reason], "o motivo pronto, nas duas línguas: " .. reason)
		t.check(#ban.DisplayReason <= 400 and #ban.PrivateReason <= 1000 and not string.find(ban.DisplayReason, "http"), "cabe no que o Roblox aceita: " .. reason)
	end
	t.eq(Rules.Packet({ Kind = "Say", Text = " oi " }).Text, "oi", "o recado de outro servidor")
	t.eq(Rules.Packet({ Kind = "Say", Text = string.rep("a", 500) }), nil, "comprido demais: fora")
	t.check(Rules.Packet({ Kind = "Vip", Id = 9, On = false }).On == false and Rules.Packet({ Kind = "Vip", Id = 9 }) == nil and Rules.Packet({ Kind = "Ban", Id = 9 }) == nil and Rules.Packet("oi") == nil, "só o que se conhece")
	local list = {}
	for i = 1, A.Keep + 5 do
		Rules.Push(list, i)
	end
	t.eq(#list .. "," .. list[1] .. "," .. list[A.Keep], A.Keep .. "," .. A.Keep + 5 .. ",6", "o registro guarda as últimas, a mais nova na frente")
	t.eq(A.Keep, 20, "vinte")
	t.check(Rules.Stay("oi") == A.Note.Stay[1] and Rules.Stay(string.rep("a", 120)) == A.Note.Stay[2] and Rules.Stay(string.rep("a", 60)) > A.Note.Stay[1], "o recado comprido fica mais tempo")
	t.check(Rules.Free({}) and Rules.Free({ Carrying = true }) and not Rules.Free({ Tutorial = true }) and not Rules.Free({ Cinema = true }) and not Rules.Free({ Chased = true }), "não entra na lição, em cena nem na fuga")
	t.check(Rules.Free({ Holding = true, Chased = true }, true) and not Rules.Free({ Comic = true }, true), "já na tela, só uma tela cheia o tira")

	---------------------------------------------------------------- um servidor de mentira
	local OWNER, TOP = 1000, 2000
	local function world(over: any?): any
		local w: any = {
			here = {}, replies = {}, shown = {}, sent = {}, bans = {}, unbans = {}, kicks = {}, told = {}, marks = {}, disk = {}, pauses = {}, now = 5000, clock = 100, accounts = { Longe_1 = 77, Dona = TOP, smurf = OWNER },
			filter = function(text) return text end, allow = true, owns = {},
		}
		for key, value in over or {} do
			w[key] = value
		end
		local function fail(name: string)
			if w[name] then
				error(name .. " fora do ar")
			end
		end
		local store = {
			GetAsync = function(_, key) fail("storeDown") return w.disk[key] end,
			SetAsync = function(_, key, value) fail("storeDown") w.disk[key] = value end,
			RemoveAsync = function(_, key) fail("storeDown") w.disk[key] = nil end,
		}
		-- a loja de verdade: quem comprou o VIP está em w.owns
		w.store = Store.Make({
			Cfg = Config.Store, Now = function() return w.clock end, PlayerById = function(id) return w.here[id] end,
			Profile = function(player) return if player.gone then nil else player.profile end,
			Save = function() w.saved = true return true end,
			Owns = function(player, pass)
				fail("robloxDown")
				return w.owns[player.UserId] == true and pass == Config.Store.Items.Vip.Id
			end,
			Bought = function() return false end, Prompt = function() end, Allow = function() return true end, Changed = function(player) player.pushed = (player.pushed or 0) + 1 end,
			Granted = function(player, key, bought, now) table.insert(player.got, key .. "," .. tostring(bought) .. "," .. tostring(now == true)) end,
			Taken = function(player, key) table.insert(player.got, "-" .. key) end,
			Party = function() end, PartyOver = function() end, Notify = function() end, Pose = function() return true end, Dance = function() return true end, Dress = function() end,
			Restyle = function() end, Free = function() return true end, Speed = function() end, Day = function() return 1 end, Later = function(_, fn) w.later = fn end,
		})
		function w.join(id: number, name: string): any
			local player = { UserId = id, Name = name, DisplayName = string.upper(name), got = {}, profile = { Data = {}, CanSave = true } }
			w.here[id] = player
			return player
		end
		w.sys = Admin.Make({
			Owner = OWNER,
			GroupOwner = function() fail("groupDown") return TOP end,
			Allow = function() return w.allow end,
			Reply = function(player, kind, ...) table.insert(w.replies, { player, kind, ... }) end,
			People = function() local all = {} for _, p in w.here do table.insert(all, p) end return all end,
			PlayerById = function(id) return w.here[id] end,
			Filter = function(text, player) t.eq(player.UserId, OWNER, "o filtro sabe quem escreveu") fail("filterDown") return w.filter(text) end,
			Show = function(text) table.insert(w.shown, text) end,
			Publish = function(packet) fail("messagesDown") table.insert(w.sent, packet) end,
			IdOf = function(name) return w.accounts[name] or error("essa conta não existe") end,
			NameOf = function(id) for name, other in w.accounts do if other == id then return name end end error("?") end,
			Ban = function(config) fail("banDown") table.insert(w.bans, config) end,
			Unban = function(config) fail("banDown") table.insert(w.unbans, config) end,
			Kick = function(player) table.insert(w.kicks, player.UserId) end,
			Store = function() return store end,
			Gift = function(player, on, now) return w.store.Gift(player, "Vip", on, now) end,
			Whose = function(player) return w.store.Whose(player, "Vip") end,
			Tell = function(player, key) table.insert(w.told, player.UserId .. ":" .. key) end,
			Mark = function(player, open, seal) player.open, player.seal = open, seal end,
			Now = function() return w.now end, Clock = function() return w.clock end,
			Pause = function(seconds) table.insert(w.pauses, seconds) if w.onPause then w.onPause(#w.pauses) end end,
		})
		w.owner = w.join(OWNER, "smurf")
		function w.enter(player: any)
			w.store.OnLoaded(player)
			w.sys.Enter(player, function(fn) fn() end)
		end
		-- um pedido do dono: devolve deu certo?, a chave do aviso e os args
		function w.ask(...: any): (any, any, any)
			table.clear(w.replies)
			w.sys.Request(w.owner, ...)
			if (...) == "Look" then -- só olhar: vem o estado e mais nada
				t.eq(#w.replies .. w.replies[1][2], "1State", "o que há agora")
				return true, nil, nil
			end
			local last = w.replies[#w.replies]
			t.eq(last[2], "Done", "todo pedido do dono tem resposta")
			return last[3], last[4], last[5]
		end
		function w.reply(kind: string): any
			for _, row in w.replies do
				if row[2] == kind then
					return row[3]
				end
			end
			return nil
		end
		return w
	end

	---------------------------------------------------------------- quem não é o dono: silêncio, e nada acontece
	local w = world()
	local bia = w.join(7, "bia")
	bia.GameOwner, bia.open = true, true -- mesmo que a tela dela diga que é
	for _, call in { { "Look" }, { "Say", "All", "oi" }, { "Find", "Longe_1" }, { "Vip", 7, true }, { "Kick", OWNER }, { "Ban", OWNER, "Forever", "Rude" }, { "Unban", 7 }, { "Seal", true }, { nil }, { {} } } do
		w.sys.Request(bia, table.unpack(call))
	end
	w.sys.Request(nil, "Look")
	w.sys.Request({ UserId = tostring(OWNER) }, "Look")
	t.eq(#w.replies + #w.shown + #w.sent + #w.bans + #w.unbans + #w.kicks + #w.told, 0, "quem não é o dono não recebe resposta nem faz nada")
	t.eq(next(w.disk), nil, "nem grava")
	w.sys.Enter(bia, function(fn) fn() end)
	t.check(bia.seal == nil and w.owner.seal == nil, "o selo não é dela")

	---------------------------------------------------------------- o que o painel mostra
	t.eq(w.ask("Look"), true, "o dono abre")
	local state = w.reply("State")
	t.eq(#state.People .. "," .. state.People[1].Name .. "," .. tostring(state.People[2].Safe) .. "," .. tostring(state.People[1].Safe), "2,bia,true,false", "todos daqui, em ordem; o dono é protegido")
	t.eq(state.People[1].Display, "BIA", "o nome de tela também")
	w.replies = {}
	w.sys.Request(w.owner, "Dinheiro", 7, 1e9)
	t.eq(#w.replies, 0, "pedido que não existe não faz nada")
	w.allow = false
	t.eq(select(2, w.ask("Say", "Here", "oi")), "ADM_SLOW", "toques demais")
	t.eq(#w.shown, 0, "e o recado não saiu")
	w.allow = true

	---------------------------------------------------------------- o recado
	t.eq(select(2, w.ask("Say", "Here", "  Oi,  gente! ")), "ADM_SAY_DONE", "sai")
	t.eq(w.shown[1] .. "|" .. #w.sent, "Oi, gente!|0", "só neste servidor")
	t.eq(select(2, w.ask("Say", "Here", "outro")), "ADM_SAY_WAIT", "um de cada vez")
	t.eq(select(2, w.ask("Say", "All", "Atualização hoje!")), "ADM_SAY_DONE", "para todos")
	t.eq(w.sent[1].Kind .. ":" .. w.sent[1].Text .. "|" .. w.shown[2], "Say:Atualização hoje!|Atualização hoje!", "vai para os outros e aparece aqui")
	w.clock += A.SayEvery
	t.eq(w.ask("Say", "Here", "voltei"), true, "passou a espera deste servidor")
	t.eq(select(2, w.ask("Say", "All", "de novo")), "ADM_SAY_WAIT", "a de todos é maior")
	w.clock += A.AllEvery
	w.filter = function(text) return (string.gsub(text, "feio", "####")) end
	t.eq(select(2, w.ask("Say", "All", "seu feio")), "ADM_FILTER_CUT", "o filtro cortou: não sai")
	w.filterDown = true
	t.eq(select(2, w.ask("Say", "All", "oi")), "ADM_FILTER_DOWN", "o filtro caiu: não sai")
	w.filterDown = false
	w.messagesDown = true
	t.eq(select(2, w.ask("Say", "All", "oi")), "ADM_ALL_DOWN", "o MessagingService caiu: o dono sabe")
	t.eq(#w.shown .. "," .. #w.sent, "3,1", "nada do que falhou apareceu, nem o texto original")
	w.messagesDown = false
	t.eq(w.ask("Say", "All", "agora foi"), true, "a falha não gasta a vez")
	for _, bad in { { "Say", "Here", "" }, { "Say", "Here", string.rep("a", 121) }, { "Say", "Mundo", "oi" }, { "Say" } } do
		t.eq(w.ask(table.unpack(bad, 1, 3)), false, "recado que não vale")
	end
	w.sys.Heard({ Kind = "Say", Text = "de outro servidor" })
	w.sys.Heard({ Kind = "Say", Text = 5 })
	w.sys.Heard(nil)
	t.eq(w.shown[#w.shown], "de outro servidor", "o que chega dos outros aparece")

	---------------------------------------------------------------- achar uma conta
	t.eq(select(2, w.ask("Find", "não é nome")), "ADM_NAME_BAD", "não é nome")
	t.eq(select(2, w.ask("Find", "Ninguem_9")), "ADM_NAME_NONE", "não existe")
	t.eq(w.ask("Find", " @Longe_1 "), true, "achou")
	local far = w.reply("Person")
	t.eq(far.Id .. far.Name .. tostring(far.Here) .. tostring(far.Vip) .. tostring(far.Safe), "77Longe_1falsenilfalse", "quem é")
	w.ask("Find", "Dona")
	t.eq(w.reply("Person").Safe, true, "a conta dona do grupo é protegida")

	---------------------------------------------------------------- banir
	t.eq(select(2, w.ask("Ban", 555, "Day", "Rude")), "ADM_FAIL", "uma conta que o painel não mostrou não se bane")
	t.eq(select(2, w.ask("Ban", OWNER, "Day", "Rude")), "ADM_SELF", "o dono não bane a si mesmo")
	t.eq(select(2, w.ask("Ban", TOP, "Day", "Rude")), "ADM_GROUP_OWNER", "nem o dono do grupo")
	t.eq(select(2, w.ask("Ban", 77, "Day", nil)), "ADM_BAN_PICK", "sem motivo, não")
	t.eq(select(2, w.ask("Ban", 77, "Seculo", "Rude")), "ADM_BAN_PICK", "sem tempo, não")
	t.eq(#w.bans, 0, "ninguém foi banido até aqui")
	for i, span in Rules.Spans do
		local ok, key, args = w.ask("Ban", 77, span, "Cheat")
		t.eq(tostring(ok) .. key .. args.name, "trueADM_BAN_DONELonge_1", "bane: " .. span)
		t.eq(w.bans[i].Duration, Rules.Seconds(span), "com o tempo certo: " .. span)
	end
	w.banDown = true
	t.eq(select(2, w.ask("Ban", 7, "Hour", "Talk")), "ADM_BAN_DOWN", "o Roblox recusou: o dono sabe")
	t.eq(select(2, w.ask("Unban", 77)), "ADM_BAN_DOWN", "ao tirar também")
	w.banDown = false
	t.eq(w.ask("Unban", 77), true, "tira o banimento")
	t.eq(w.unbans[1].UserIds[1] .. tostring(w.unbans[1].ApplyToUniverse), "77true", "do jogo inteiro, como o banimento")
	local z = world({ groupDown = true })
	z.join(7, "bia")
	z.ask("Look")
	t.eq(select(2, z.ask("Ban", 7, "Hour", "Rude")), "ADM_GROUP_DOWN", "sem saber quem é o dono do grupo, ninguém é banido")
	z.groupDown = false
	t.eq(z.ask("Ban", 7, "Hour", "Rude"), true, "soube: agora sim")

	---------------------------------------------------------------- expulsar
	t.eq(select(2, w.ask("Kick", 77)), "ADM_GONE", "quem não está aqui não se expulsa")
	t.eq(select(2, w.ask("Kick", OWNER)), "ADM_SELF", "nem o dono")
	w.join(TOP, "Dona")
	t.eq(select(2, w.ask("Kick", TOP)), "ADM_GROUP_OWNER", "nem o dono do grupo")
	t.eq(w.ask("Kick", 7), true, "a pessoa sai")
	t.eq(table.concat(w.kicks, ",") .. "," .. #w.bans, "7,4", "só ela, sem banir")

	---------------------------------------------------------------- o VIP de presente
	w = world()
	bia = w.join(7, "bia")
	w.ask("Look")
	t.eq(select(2, w.ask("Vip", 7, true)), "ADM_VIP_DONE", "dá")
	t.eq(w.disk["7"].By .. "," .. w.disk["7"].At, OWNER .. ",5000", "guardado com quem deu e quando")
	t.eq(tostring(w.store.Has(bia, "Vip")) .. w.store.Times(bia, "Rob") .. w.store.Whose(bia, "Vip") .. bia.got[1] .. w.told[1], "true1.25GivenVip,false,true7:ADM_VIP_GOT", "vale na hora, igual ao comprado, e ela é avisada")
	t.eq(w.store.State(bia).Vip, true, "a tela dela sabe")
	t.eq(next(bia.profile.Data), nil, "o save dela não mudou")
	t.eq(w.saved, nil, "nem foi gravado")
	t.eq(w.reply("Person").Vip, "Given", "o painel mostra que é presente")
	t.eq(select(2, w.ask("Vip", 7, false)), "ADM_NOVIP_DONE", "tira")
	t.eq(tostring(w.store.Has(bia, "Vip")) .. w.store.Times(bia, "Farm") .. tostring(w.disk["7"]) .. bia.got[2] .. w.told[2], "false1nil-Vip7:ADM_VIP_OVER", "e acaba")
	t.eq(select(2, w.ask("Vip", 7, "sim")), "ADM_FAIL", "sim ou não")
	t.eq(select(2, w.ask("Vip", 12345, true)), "ADM_FAIL", "conta que o painel não mostrou")

	-- comprou E ganhou: vale uma vez só, e tirar o presente não tira o comprado
	w.owns[8] = true
	local caio = w.join(8, "caio")
	w.enter(caio)
	t.eq(w.store.Whose(caio, "Vip"), "Paid", "comprou")
	w.ask("Look")
	w.ask("Vip", 8, true)
	t.eq(w.store.Times(caio, "Rob") .. "," .. #caio.got, "1.25,1", "o presente não soma em dobro")
	t.eq(#w.told, 2, "nem avisa quem já tinha")
	w.ask("Vip", 8, false)
	t.eq(tostring(w.store.Has(caio, "Vip")) .. w.store.Whose(caio, "Vip") .. #w.told, "truePaid2", "quem comprou continua com ele")
	-- ganhou primeiro e comprou depois (o Roblox só confirma mais tarde)
	local duda = w.join(9, "duda")
	w.disk["9"] = { By = OWNER, At = 1 }
	w.sys.Enter(duda, function(fn) fn() end)
	t.eq(w.store.Whose(duda, "Vip") .. duda.got[1], "GivenVip,false,false", "o presente chega na entrada")
	w.owns[9] = true
	w.ask("Look")
	w.ask("Vip", 9, false)
	t.eq(tostring(w.store.Has(duda, "Vip")) .. w.store.Whose(duda, "Vip"), "truePaid", "antes de tirar, pergunta ao Roblox: ela comprou")
	-- o Roblox não respondeu na hora de tirar: quem comprou recebe de volta assim que ele responde
	local edu = w.join(10, "edu")
	w.disk["10"] = { By = OWNER, At = 1 }
	w.sys.Enter(edu, function(fn) fn() end)
	w.owns[10], w.robloxDown = true, true
	w.ask("Look")
	w.ask("Vip", 10, false)
	w.robloxDown = false
	w.later()
	t.eq(tostring(w.store.Has(edu, "Vip")) .. w.store.Whose(edu, "Vip"), "truePaid", "o comprado volta")

	-- fora daqui: grava, avisa os outros servidores e vale na entrada
	w.ask("Find", "Longe_1")
	t.eq(w.ask("Vip", 77, true), true, "por nome")
	t.eq(w.sent[#w.sent].Kind .. w.sent[#w.sent].Id .. tostring(w.sent[#w.sent].On), "Vip77true", "os outros servidores sabem")
	w.messagesDown = true
	t.eq(w.ask("Vip", 77, true), true, "sem o aviso, vale na próxima entrada")
	w.messagesDown = false
	w.ask("Find", "Longe_1")
	t.eq(w.reply("Person").Vip, "Given", "o painel lembra o presente de quem está longe")
	local far2 = w.join(77, "Longe_1")
	w.enter(far2)
	t.eq(w.store.Has(far2, "Vip"), true, "entrou: tem")
	w.sys.Heard({ Kind = "Vip", Id = 77, On = false })
	t.eq(w.store.Has(far2, "Vip"), false, "e o que outro servidor manda vale aqui")
	w.sys.Heard({ Kind = "Vip", Id = 4444, On = true })

	-- a DataStore fora do ar: ninguém ganha pela metade, e ninguém fica preso na entrada
	w.storeDown = true
	t.eq(select(2, w.ask("Vip", 7, true)), "ADM_STORE_DOWN", "não guardou: não deu")
	t.eq(w.store.Has(bia, "Vip"), false, "e não vale nem agora")
	local fe = w.join(11, "fe")
	w.enter(fe)
	t.eq(w.store.Has(fe, "Vip"), false, "entra sem o presente")
	t.check(#w.pauses >= 3 and w.pauses[1] <= 10, "e ele pergunta de novo algumas vezes, a primeira logo")
	-- o Roblox voltou na segunda tentativa: o presente chega na mesma visita. Quem saiu no meio não é perguntado de novo
	w.disk["21"] = { By = OWNER, At = 1 }
	table.clear(w.pauses)
	local rita = w.join(21, "rita")
	w.onPause = function(n) if n == 2 then w.storeDown = false end end
	w.sys.Enter(rita, function(fn) fn() end)
	t.eq(w.store.Whose(rita, "Vip") .. #w.pauses, "Given2", "o presente chega assim que o Roblox responde")
	w.storeDown = true
	table.clear(w.pauses)
	local sara = w.join(22, "sara")
	w.onPause = function() w.here[22] = nil end
	w.sys.Enter(sara, function(fn) fn() end)
	t.eq(#w.pauses, 1, "quem saiu não segura nada")
	w.onPause = nil
	w.owns[12] = true
	local gui = w.join(12, "gui")
	w.enter(gui)
	t.eq(w.store.Has(gui, "Vip"), true, "e quem comprou tem o dele do mesmo jeito")
	w.enter(w.owner)
	t.eq(tostring(w.owner.open) .. tostring(w.owner.seal), "truetrue", "o painel abre assim mesmo, com o selo")
	w.storeDown = false
	-- saiu enquanto o Roblox respondia
	w.disk["13"] = { By = OWNER, At = 1 }
	local hugo = w.join(13, "hugo")
	w.sys.Enter(hugo, function(fn) hugo.gone, w.here[13] = true, nil fn() end)
	t.eq(#hugo.got, 0, "quem já saiu não ganha nada")

	---------------------------------------------------------------- o selo do dono
	t.eq(w.ask("Seal", false), true, "desliga")
	t.eq(tostring(w.owner.open) .. tostring(w.owner.seal) .. tostring(w.reply("State").Seal), "truefalsefalse", "o selo some; o painel continua")
	local other = world({ disk = w.disk })
	other.owner.seal = nil
	local slow = {}
	other.sys.Enter(other.owner, function(fn) table.insert(slow, fn) end)
	t.eq(tostring(other.owner.open) .. tostring(other.owner.seal), "truefalse", "na visita seguinte ele não aparece nem por um instante")
	for _, fn in slow do
		fn()
	end
	t.eq(other.owner.seal, false, "e continua desligado")
	other.ask("Seal", true)
	t.eq(other.owner.seal, true, "liga de novo")
	t.eq(select(2, other.ask("Seal", 1)), "ADM_FAIL", "sim ou não")

	---------------------------------------------------------------- o registro
	w = world()
	w.join(7, "bia")
	w.ask("Look")
	w.ask("Say", "Here", "oi")
	w.now += 60
	w.ask("Vip", 7, true)
	w.ask("Ban", 7, "Day", "Grief")
	w.ask("Ban", OWNER, "Day", "Grief")
	local log = w.reply("State").Log
	t.eq(#log .. log[1].What .. log[1].Name .. log[1].Span .. log[1].Why .. log[2].What .. log[2].At .. log[3].What .. log[3].Text, "3BanbiaDayGriefVip5060Hereoi", "quem, o quê e quando; o que não aconteceu não entra")
	for i = 1, 30 do
		w.clock += A.SayEvery
		w.ask("Say", "Here", "recado " .. i)
	end
	t.eq(#w.reply("State").Log .. w.reply("State").Log[1].Text, "20recado 30", "só as vinte últimas")

	---------------------------------------------------------------- os textos e as ligações
	for _, group in { { "ADM_SPAN_", Rules.Spans }, { "ADM_WHY_", Rules.Reasons }, { "ADM_BAN_", Rules.Reasons }, { "ADM_LOG_", { "Here", "All", "Vip", "NoVip", "Kick", "Ban", "Unban" } } } do
		for _, id in group[2] do
			t.check(Strings.pt[group[1] .. id] ~= nil and Strings.en[group[1] .. id] ~= nil, "tem texto: " .. group[1] .. id)
		end
	end
	local function has(path: string, text: string, why: string)
		t.check(string.find(t.readFile("avenida/src/" .. path), text, 1, true) ~= nil, why)
	end
	has("ServerScriptService/Main.server.luau", 'table.insert(SYSTEMS, "Admin")', "o servidor liga")
	has("ServerScriptService/Main.server.luau", "Registry.Admin.OnLoaded", "e pergunta na entrada")
	has("ServerScriptService/Game/Remotes.luau", 'Remotes.Admin = make("RemoteEvent", "Admin")', "o remoto só vai e volta para o dono")
	local source = t.readFile("avenida/src/ServerScriptService/Game/Admin.luau")
	for _, never in { "Analytics.Log", "Registry.Data", "LoadCharacter", "PivotTo", "AddMoney", "Wallet" } do
		t.check(string.find(source, never, 1, true) == nil, "o painel não mexe com " .. never)
	end
	t.check(string.find(t.readFile("avenida/src/ReplicatedStorage/Shared/AdminRules.luau"), "9317657700", 1, true) == nil, "o número da conta não vai para a tela")
end
