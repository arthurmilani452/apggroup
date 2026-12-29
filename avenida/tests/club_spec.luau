-- A comunidade e o like: as contas (Shared/ClubRules) e o servidor (Game/Club: o Make e o Init de verdade) com um Roblox falso que guarda a resposta de "é do
-- grupo?" como o de verdade: uma por lado (o servidor e a tela têm cada um a sua), e quem perguntou cedo demais fica com o "não" até a pessoa sair do jogo.
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local LookRules = t.require("ReplicatedStorage/Shared/LookRules")
	local MenuRules = t.require("ReplicatedStorage/Shared/MenuRules")
	local Rules = t.require("ReplicatedStorage/Shared/ClubRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local C = Config.Club
	local DONE = Config.Tutorial.Steps + 1

	---------------------------------------------------------------- os números combinados
	do
		t.eq(C.On, true, "ligado")
		t.eq(C.Group, 869887016, "o grupo do estúdio")
		t.eq(C.Cookies, 3, "três biscoitos, uma vez")
		t.eq(Rules.Percent(), 5, "5% nas lojas")
		t.eq(Rules.Times(true), 1.05, "em quantas vezes")
		t.eq(Rules.Times(false), 1, "quem não é, nada")
		t.eq(C.Invite.Good, 2, "da segunda entrega boa em diante")
		t.eq(C.Invite.Most, 3, "o convite, três vezes na vida")
		t.eq(C.Like.After, 900, "o de curtir, com 15 minutos somados")
		t.eq(C.Like.Most, 2, "e duas vezes na vida")
	end

	---------------------------------------------------------------- o save
	do
		local clean = Rules.Clean(nil)
		t.check(clean.Paid == false and clean.Asked == 0 and clean.Liked == 0, "save vazio")
		local odd = Rules.Clean({ Paid = 1, Asked = 0 / 0, Liked = -3 })
		t.check(odd.Paid == false and odd.Asked == 0 and odd.Liked == 0, "save torto")
		local save = Rules.Clean({ Paid = false, Asked = 2, Liked = 1 })
		t.eq(Rules.Pay(save), true, "paga")
		t.eq(Rules.Pay(save), false, "uma vez só")
		t.check(save.Paid == true and save.Asked == 2 and save.Liked == 1, "sem mexer no resto")
		t.eq(Rules.Seen(save, "Club"), 3, "mais um convite visto")
		t.eq(Rules.Seen(save, "Like"), 2, "mais um lembrete visto")
		t.check(save.Asked == 3 and save.Liked == 2, "cada um na sua conta")
		t.eq(Rules.Seen(save, "Fav"), 1, "o de favoritar tem a conta dele")
		t.check(Rules.Clean({ Star = 1 }).Star == false and Rules.Clean({ Star = true, Faved = 2 }).Faved == 2, "e o sim fica guardado")
		t.eq(Rules.Seen(save, "Outro"), 0, "nome que não existe não conta nada")
	end

	---------------------------------------------------------------- que cartão vem nesta entrega
	do
		local function card(x: any): string?
			local facts: any = { Fav = true, Good = true, Goods = 2, Grown = true, Mine = true, Seen = false, Out = true, Seconds = 9999, Save = Rules.Clean(x.Save) }
			for key, value in x do
				if key ~= "Save" then
					facts[key] = value
				end
			end
			return Rules.Card(facts)
		end
		-- o de favoritar (dono, 29/12): vem depois dos outros, longe deles, e nunca mais para quem já disse sim
		local none = { Asked = 3, Liked = 2 }
		t.eq(card({ Fav = false }), "Club", "o convite vem antes")
		t.eq(card({ Fav = false, Save = { Asked = 3 } }), "Like", "o de curtir também")
		t.eq(card({ Fav = false, Save = none }), "Fav", "sem os outros: favoritar")
		t.eq(card({ Fav = false, Save = none, Mine = false, Taken = true, Since = 5 }), nil, "a nota rápida acabou de perguntar: espera")
		t.eq(card({ Fav = false, Save = none, Mine = false, Taken = true, Since = C.Fav.Gap }), "Fav", "e depois do respiro pode")
		t.eq(card({ Fav = false, Save = none, Mine = false }), nil, "mas enquanto ela não perguntou, a visita é dela")
		t.eq(card({ Fav = false, Save = none, Seconds = C.Fav.After - 1 }), nil, "só para quem já jogou um tempinho")
		t.eq(card({ Fav = false, Save = none, Goods = 1 }), nil, "e na segunda entrega boa em diante")
		t.eq(card({ Fav = false, Save = none, Good = false }), nil, "numa entrega boa")
		t.eq(card({ Fav = false, Seen = true, Since = C.Fav.Gap - 1 }), nil, "acabou de ver outro cartão: espera")
		t.eq(card({ Fav = false, Seen = true, Since = C.Fav.Gap }), "Fav", "passou o respiro: pode, na mesma visita")
		t.eq(card({ Fav = false, Save = { Asked = 3, Liked = 2, Faved = C.Fav.Most } }), nil, "já pediu vezes demais na vida")
		t.eq(card({ Fav = false, Save = { Asked = 3, Liked = 2, Star = true } }), nil, "já favoritou")
		t.eq(card({}), "Club", "a segunda entrega boa: o convite")
		t.eq(card({ Goods = 1 }), nil, "na primeira ainda não, e o de curtir espera a vez dele")
		t.eq(card({ Goods = 7 }), "Club", "passou da segunda: continua valendo")
		t.eq(card({ Good = false }), nil, "a entrega foi fraca")
		t.eq(card({ Grown = false }), nil, "ainda na lição")
		t.eq(card({ Seen = true }), nil, "um por visita")
		t.eq(card({ Mine = false }), "Club", "o PRIMEIRO convite da vida passa na frente da nota rápida: quase ninguém volta no dia seguinte")
		t.eq(card({ Mine = false, Goods = 1 }), nil, "mas espera a segunda entrega boa")
		t.eq(card({ Mine = false, Taken = true }), nil, "a nota rápida já perguntou nesta visita: a visita é dela")
		t.eq(card({ Mine = false, Save = { Asked = 1 } }), nil, "do segundo convite em diante, a nota rápida vem antes")
		t.eq(card({ Mine = false, Out = false }), nil, "e o de curtir também espera ela")
		t.eq(card({ Mine = false, Save = { Paid = true } }), nil)
		t.eq(card({ Save = { Asked = 2 } }), "Club", "a terceira vez")
		t.eq(card({ Save = { Asked = 3 } }), "Like", "acabaram as três: o de curtir")
		t.eq(card({ Out = false }), "Like", "quem é da comunidade nunca vê o convite")
		t.eq(card({ Out = false, Goods = 1 }), "Like", "e o de curtir não espera a segunda entrega")
		t.eq(card({ Save = { Paid = true } }), "Like", "já ganhou e saiu do grupo: ninguém insiste")
		t.eq(card({ Out = false, Seconds = 899 }), nil, "antes dos 15 minutos, não")
		t.eq(card({ Out = false, Seconds = 900 }), "Like", "com 15, sim")
		t.eq(card({ Out = false, Save = { Liked = 1 } }), "Like", "a segunda vez")
		t.eq(card({ Out = false, Save = { Liked = 2 } }), nil, "depois, nunca mais")
		t.eq(card({ Seconds = 0 / 0, Out = false }), nil, "tempo estranho: não")
		for _, pending in { 0, 1 } do
			t.eq(Rules.Mine(pending), false, "a nota rápida ainda vem: Rated = " .. pending)
		end
		t.eq(Rules.Mine(2), true, "ela já teve a vez dela")
		t.eq(Rules.Mine(nil), false, "sem saber, espera")
	end

	---------------------------------------------------------------- a faixa da janela PRESENTES e a bolinha
	do
		local out, new, got = { Member = false, Paid = false }, { Member = true, Paid = false }, { Member = true, Paid = true }
		t.eq(Rules.Strip(nil, false), nil, "desligado, ou na lição: sem faixa")
		t.eq(Rules.Strip(out, false), "Join", "quem não é: ENTRAR")
		t.eq(Rules.Strip(out, nil), "Join", "ainda sem resposta: ENTRAR (o Roblox diz se já é)")
		t.eq(Rules.Strip(new, true), "Take", "é e não pegou: PEGAR")
		t.eq(Rules.Strip(out, true), "Take", "acabou de entrar e o servidor ainda não sabe")
		t.eq(Rules.Strip(got, true), "Got", "recebido")
		t.eq(Rules.Strip({ Member = false, Paid = true }, false), "Join", "saiu do grupo: pode voltar pelos 5%")
		t.eq(Rules.Strip({ Member = false, Paid = true }, nil), "Got", "sem resposta do Roblox: o que o save diz")
		local function bell(club: any): number
			return MenuRules.Waiting({ Tutorial = DONE, Club = club }).Gifts or 0
		end
		t.eq(bell(new), 1, "a bolinha: é da comunidade e não pegou")
		t.eq(bell(got), 0, "pegou: some")
		t.eq(bell(out), 0, "quem não é nunca ganha bolinha")
		t.eq(bell(nil), 0, "desligado")
		t.eq((MenuRules.Waiting({ Tutorial = DONE, Club = new }, { Gifts = 2 })).Gifts, 3, "e soma com os do pombo")
		t.eq((MenuRules.Waiting({ Tutorial = 2, Club = new })).Gifts, nil, "na lição, nada")
	end

	---------------------------------------------------------------- o Roblox de mentira: a armadilha dele e o servidor em cima
	-- a resposta fica guardada por lado; a do cliente some quando a pessoa entra pela janela do jogo, a do servidor não
	local function robloxOf(member: boolean): any
		local r: any = { member = member, kept = {}, asks = { Server = 0, Role = 0, Client = 0 }, down = 0 }
		function r.ask(side: string): boolean?
			r.asks[side] += 1
			if r.down > 0 then
				r.down -= 1
				return nil
			end
			if r.kept[side] == nil then
				r.kept[side] = r.member
			end
			return r.kept[side]
		end
		function r.join() -- o GroupService:PromptJoinAsync
			r.member, r.kept.Client = true, nil
		end
		function r.leave() -- a pessoa sai do jogo: as guardas dela somem
			r.kept = {}
		end
		return r
	end
	do
		local r = robloxOf(false)
		r.ask("Server")
		r.join()
		t.eq(r.ask("Server"), false, "a armadilha: perguntou antes, o servidor fica com o não")
		t.eq(r.ask("Client"), true, "e a tela sabe a verdade")
	end

	local warned: { string } = {}
	local function load(services: any, registry: any): any
		local Shared = setmetatable({}, { __index = function(_, name) return name end })
		services.ReplicatedStorage = { Shared = Shared }
		return luau.load(t.readFile("avenida/src/ServerScriptService/Game/Club.luau"), {
			debugName = "Club",
			environment = setmetatable({
				script = { Parent = { Registry = "Registry" } },
				game = { GetService = function(_, name) return services[name] or {} end },
				require = function(name) return if name == "Registry" then registry else t.require("ReplicatedStorage/Shared/" .. name) end,
				warn = function(...) table.insert(warned, table.concat({ ... }, " ")) end,
				task = services.Task,
			}, { __index = getfenv() }) :: any,
		})()
	end
	local Club = load({}, {})

	-- uma pessoa, com o save, o relógio e o Roblox dela. w.visit() = ela entra (ou volta) num servidor
	local function world(member: boolean, given: any?): any
		local x = given or {}
		local w: any = { now = 1000, play = x.play or 4000, waits = 0, pushes = 0, logs = {}, who = { UserId = 7 }, rb = robloxOf(member) }
		w.data = { Tutorial = x.step or DONE, Rated = x.rated or 2, Looks = { Cookies = 0, Own = {}, On = "" }, Club = x.club or { Paid = false, Asked = 0, Liked = 0 } }
		w.profile = { Data = w.data, CanSave = true, Final = false }
		function w.visit()
			if w.sys then
				w.sys.OnPlayerRemoving(w.who)
			end
			w.rb.leave()
			w.sys = Club.Make({
				Now = function() return w.now end,
				Wait = function(seconds) w.waits += 1; w.now += seconds; if w.onWait then w.onWait() end end,
				Profile = function() return w.profile end,
				PlayTime = function() return w.play end,
				In = function() if w.onAsk then w.onAsk() end return w.rb.ask("Server") end,
				Role = function() return w.rb.ask("Role") end,
				Push = function() w.pushes += 1 end,
				Log = function(_, event, value, fields) table.insert(w.logs, { event = event, value = value, fields = fields }) end,
				Taken = function() return w.taken == true end,
			})
			return w.sys
		end
		-- a tela olha primeiro, e conta ao servidor
		function w.look()
			if w.rb.ask("Client") then
				return w.sys.Member(w.who)
			end
			w.sys.Out(w.who)
			return nil
		end
		-- o botão ENTRAR
		function w.join()
			w.rb.join()
			return w.sys.Take(w.who, true)
		end
		function w.times(): number
			return w.sys.Times(w.who, "Rob")
		end
		function w.cookies(): number
			return w.data.Looks.Cookies
		end
		w.visit()
		return w
	end

	---------------------------------------------------------------- o mais fácil de errar: o servidor NUNCA pergunta antes da hora
	do
		local w = world(false)
		w.look()
		for amount = 100, 500, 100 do
			w.sys.Ask(w.who, amount)
		end
		w.sys.Seen(w.who, "Club")
		w.sys.State(w.who)
		w.times()
		t.eq(w.rb.asks.Server + w.rb.asks.Role, 0, "entrou, jogou, viu o convite: o servidor não perguntou nada ao Roblox")
		local ok, got = w.join()
		t.eq(ok, true, "entrou no grupo pelo jogo: o servidor pergunta pela primeira vez, e a resposta é nova")
		t.eq(got.cookies, 3, "o prêmio")
		t.eq(w.rb.asks.Server, 1, "uma pergunta")
		t.eq(w.rb.asks.Role, 0, "sem precisar da segunda chance")
		t.eq(w.cookies(), 3, "na conta")
		t.eq(w.data.Club.Paid, true, "marcado no save")
		t.eq(w.times(), 1.05, "e o bônus já vale")
		t.eq(#w.logs, 2, "dois registros: " .. #w.logs)
		t.check(w.logs[1].event == C.EventCard and w.logs[1].fields.cartao == "comunidade" and w.logs[2].event == C.Event, "o cartão que apareceu e quem entrou pelo jogo")
	end

	---------------------------------------------------------------- paga uma vez na vida
	do
		local w = world(true)
		t.eq(w.look(), true, "já era do grupo")
		t.eq(w.cookies(), 0, "olhar não paga: ela é que pega")
		local state = w.sys.State(w.who)
		t.check(state.Member == true and state.Paid == false, "a tela sabe que falta pegar")
		t.eq(w.sys.Take(w.who, false), true, "pegou")
		t.eq(#w.logs, 0, "já era: não conta como entrada pelo jogo")
		for _ = 1, 4 do
			local ok, got = w.sys.Take(w.who, true)
			t.check(ok == true and got.cookies == 0, "de novo: nada a mais")
		end
		t.eq(w.cookies(), 3, "três, e só")
		w.visit()
		w.look()
		w.sys.Take(w.who, false)
		t.eq(w.cookies(), 3, "nem na outra visita")
		t.eq(w.times(), 1.05, "o bônus continua")
		-- o prêmio é somado ao que ela tinha, sem mexer nos visuais
		local q = world(true)
		q.data.Looks = { Cookies = 4, Own = { Cristal = true }, On = "" }
		q.sys.Take(q.who, false)
		t.check(q.cookies() == 7 and LookRules.Clean(q.data.Looks).Own.Cristal == true, "soma, e o que era dela fica")
	end

	---------------------------------------------------------------- dois pedidos ao mesmo tempo (o Roblox demora): um prêmio
	do
		local w = world(true)
		w.onAsk, w.onWait = coroutine.yield, coroutine.yield -- a resposta e a espera demoram
		local got: { any } = {}
		local both = {}
		for i = 1, 2 do
			both[i] = coroutine.create(function()
				local _, prize = w.sys.Take(w.who, false)
				got[i] = prize
			end)
		end
		for _ = 1, 40 do
			for _, one in both do
				if coroutine.status(one) ~= "dead" then
					t.check(coroutine.resume(one))
				end
			end
		end
		t.check(type(got[1]) == "table" and type(got[2]) == "table", "os dois tiveram resposta")
		t.eq(got[1].cookies + got[2].cookies, 3, "um ganhou, o outro só soube que já foi")
		t.eq(w.cookies(), 3, "três na conta")
		t.eq(w.rb.asks.Server, 1, "e uma pergunta só")
	end

	---------------------------------------------------------------- mentira não paga, e não vira enxurrada de perguntas
	do
		local w = world(false)
		local ok, why = w.sys.Take(w.who, true)
		t.check(ok == false and why == "CLUB_LATER", "disse que entrou e não entrou: só o aviso calmo")
		t.check(w.cookies() == 0 and w.data.Club.Paid == false and w.times() == 1, "nada pago, nada marcado, nenhum bônus")
		t.eq(#w.logs, 0, "nem no registro")
		t.eq(w.rb.asks.Role, 1, "a segunda chance foi usada")
		for _ = 1, 50 do
			w.sys.Take(w.who, true)
			w.sys.Member(w.who)
		end
		t.eq(w.rb.asks.Server, 1, "insistiu: o servidor não pergunta ao Roblox a cada pedido")
		t.eq(w.sys.State(w.who).Member, false, "a tela não muda")
		for _, odd in { 0 / 0, "sim", {}, 1 } do
			w.sys.Take(w.who, odd)
		end
		t.eq(w.cookies(), 0)
	end

	---------------------------------------------------------------- o servidor tinha o "não" guardado: a segunda chance, que tem a guarda dela
	do
		local w = world(false)
		w.rb.kept.Server = false -- (alguém perguntou cedo demais)
		local ok = w.join()
		t.eq(ok, true, "o GetRolesInGroupAsync salva")
		t.check(w.cookies() == 3 and w.times() == 1.05, "e paga")
		-- as duas com o "não" velho: o aviso calmo, e na próxima visita está tudo lá
		w = world(false)
		w.rb.kept.Server, w.rb.kept.Role = false, false
		ok = w.join()
		t.check(ok == false and w.cookies() == 0, "não confirmou: fica para a próxima visita")
		w.visit()
		t.eq(w.look(), true, "voltou: o servidor confirma")
		t.eq(w.sys.State(w.who).Paid, false, "e o presente espera por ela")
		t.check(w.sys.Take(w.who, false) == true and w.cookies() == 3, "pegou")
		-- na mesma visita, depois de um tempo, ele pergunta de novo (a guarda da segunda vence)
		w = world(false)
		w.rb.kept.Server, w.rb.kept.Role = false, false
		w.join()
		w.rb.kept.Role = nil
		w.now += C.Again - 1
		t.eq((w.sys.Take(w.who, false)), false, "ainda no intervalo")
		w.now += 1
		t.eq((w.sys.Take(w.who, false)), true, "passou: pergunta e paga")
	end

	---------------------------------------------------------------- o Roblox não responde: tenta de novo, e desiste sem travar nem negar para sempre
	do
		local w = world(true)
		w.rb.down = 4 -- duas voltas inteiras sem resposta
		t.eq(w.sys.Take(w.who, false), true, "na terceira volta ele respondeu")
		t.eq(w.waits, 2, "esperou duas vezes")
		t.eq(w.cookies(), 3)
		w = world(true)
		w.rb.down = 999
		local ok, why = w.sys.Take(w.who, false)
		t.check(ok == false and why == "CLUB_LATER" and w.waits == C.Tries - 1, "desiste depois das tentativas")
		t.eq(w.data.Club.Paid, false, "sem marcar como pago")
		w.rb.down = 0
		w.now += C.Again
		t.check(w.sys.Take(w.who, false) == true and w.cookies() == 3, "voltou a responder: paga")
		-- um não de um lado e silêncio do outro não é um não
		w = world(true)
		w.rb.kept.Server = false
		w.rb.down = 0
		local asks = 0
		w.sys = Club.Make({
			Now = function() return w.now end, Wait = function() end, Profile = function() return w.profile end, PlayTime = function() return 0 end,
			In = function() return false end, Role = function() asks += 1; return if asks < 3 then nil else true end, Push = function() end, Log = function() end,
		})
		t.eq((w.sys.Take(w.who, false)), true, "a segunda guarda respondeu na terceira volta")
	end

	---------------------------------------------------------------- saiu do grupo: o bônus acaba na próxima visita, e o prêmio não volta
	do
		local w = world(true)
		w.look()
		w.sys.Take(w.who, false)
		w.rb.member = false
		t.eq(w.times(), 1.05, "nesta visita ainda vale")
		w.visit()
		t.eq(w.look(), nil, "a tela vê que saiu")
		t.eq(w.times(), 1, "na próxima, não")
		t.eq(w.rb.asks.Server, 1, "e o servidor nem precisa perguntar")
		t.eq(w.sys.Ask(w.who, 100), "Like", "não convida de novo quem saiu")
		-- mudou de ideia: volta pela faixa, com o bônus e sem outro prêmio
		local ok, got = w.join()
		t.check(ok == true and got.cookies == 0 and w.cookies() == 3 and w.times() == 1.05, "voltou: os 5%, sem outro prêmio")
	end

	---------------------------------------------------------------- o bônus só nas lojas, como o dos amigos
	do
		local w = world(true)
		w.look()
		t.eq(w.sys.Times(w.who, "Farm"), 1, "a máquina de dinheiro não muda")
		t.eq(w.sys.Times({ UserId = 9 }, "Rob"), 1, "quem não está aqui, nada")
		local carry = t.readFile("avenida/src/ServerScriptService/Game/Carry.luau")
		t.check(string.find(carry, 'm.Kind ~= "invasion" then Registry.Bonus.Pay(player, "Rob"', 1, true) ~= nil, "o dinheiro do cofre de outro jogador fica de fora")
	end

	---------------------------------------------------------------- perfil que não pode salvar, na lição, sem perfil, e quem sai no meio
	do
		for what, change in {
			["não pode salvar"] = function(w) w.profile.CanSave = false end,
			["já fechou o save"] = function(w) w.profile.Final = true end,
			["o save não chegou"] = function(w) w.profile = nil end,
			["na lição"] = function(w) w.data.Tutorial = 2 end,
		} do
			local w = world(true)
			change(w)
			t.eq((w.sys.Take(w.who, false)), false, what .. ": não paga")
			t.check(w.cookies() == 0 and w.data.Club.Paid == false, what .. ": nem marca")
			t.eq(w.sys.Ask(w.who, 500), nil, what .. ": nenhum cartão")
			t.eq(w.sys.State(w.who), nil, what .. ": nada na tela")
			t.eq(w.rb.asks.Server, 0, what .. ": nem gasta a pergunta")
		end
		-- na lição o bônus já vale (só o prêmio espera)
		local w = world(true, { step = 2 })
		w.look()
		t.eq(w.times(), 1.05, "na lição, quem é da comunidade já rende mais")
		-- o save fechou enquanto o Roblox pensava
		w = world(true)
		w.onAsk = function() w.profile.CanSave = false end
		t.check(w.sys.Take(w.who, false) == false and w.cookies() == 0 and w.data.Club.Paid == false, "o save fechou no meio: não paga")
		-- a pessoa saiu enquanto o Roblox pensava
		w = world(true)
		w.onAsk = function() w.sys.OnPlayerRemoving(w.who) end
		t.check(w.sys.Take(w.who, false) == false and w.cookies() == 0 and w.times() == 1, "saiu no meio: nada")
	end

	---------------------------------------------------------------- os cartões: um por visita, os limites da vida, e nunca junto da nota rápida
	do
		local w = world(false)
		w.look()
		t.eq(w.sys.Ask(w.who, 100), nil, "a primeira entrega boa: ainda não")
		t.eq(w.sys.Ask(w.who, 200), "Club", "a segunda: o convite")
		t.eq(w.data.Club.Asked, 0, "pedir não é aparecer: a tela pode estar ocupada")
		t.eq(w.sys.Ask(w.who, 1), nil, "entrega fraca")
		w.sys.Seen(w.who, "Club")
		t.eq(w.data.Club.Asked, 1, "apareceu (o pedido era de antes da entrega fraca)")
		w.sys.Seen(w.who, "Club")
		w.sys.Seen(w.who, "Like")
		t.check(w.data.Club.Asked == 1 and w.data.Club.Liked == 0, "a mesma tela não conta duas vezes")
		for _ = 1, 6 do
			t.eq(w.sys.Ask(w.who, 1e6), nil, "nesta visita, mais nenhum")
		end
		local shown = {}
		for visit = 1, 8 do
			w.visit()
			w.look()
			w.sys.Ask(w.who, 100)
			local kind = w.sys.Ask(w.who, 200)
			shown[visit] = kind or "-"
			if kind then
				w.sys.Seen(w.who, kind)
			end
			t.eq(w.sys.Ask(w.who, 1e6), nil, "um por visita")
		end
		t.eq(table.concat(shown, " "), "Club Club Like Like Fav Fav Fav -", "na vida: três convites, dois lembretes, três de favoritar, e silêncio")
		t.check(w.data.Club.Asked == 3 and w.data.Club.Liked == 2 and w.data.Club.Paid == false)
		t.eq(w.rb.asks.Server + w.rb.asks.Role, 0, "e o servidor nunca precisou perguntar")
	end
	-- quem é da comunidade: nunca o convite, só o lembrete, duas vezes
	do
		local w = world(true)
		local shown = {}
		for visit = 1, 4 do
			w.look()
			local kind = w.sys.Ask(w.who, 100)
			shown[visit] = kind or "-"
			if kind then
				w.sys.Seen(w.who, kind)
			end
			w.visit()
		end
		t.eq(table.concat(shown, " "), "Like Like - -", "membro")
		-- o servidor não conseguiu confirmar, mas a tela sabe: também não convida
		w = world(true)
		w.rb.down = 1 -- a pergunta da tela falha
		t.eq(w.rb.ask("Client"), nil)
		t.eq(w.sys.Ask(w.who, 100), "Like", "sem saber se é, não convida")
		t.eq(w.sys.Ask(w.who, 100), "Like")
		-- entrou no meio da visita: o convite que esperava a tela não volta
		w = world(false)
		w.look()
		w.sys.Ask(w.who, 100)
		w.join()
		t.eq(w.sys.Ask(w.who, 200), "Like", "entrou: agora é da comunidade")
	end
	-- a primeira visita da vida: o convite aparece, e a nota rápida (que ainda viria) fica para outra
	do
		local w = world(false, { rated = 0, play = 0 })
		w.look()
		t.eq(w.sys.Ask(w.who, 100), nil, "a primeira entrega")
		t.eq(w.sys.Holds(w.who), false, "a visita ainda é de quem chegar primeiro")
		t.eq(w.sys.Ask(w.who, 200), "Club", "a segunda: o convite")
		t.eq(w.sys.Holds(w.who), true, "a visita é dele")
		t.eq(w.sys.Ask(w.who, 300), "Club", "a tela estava ocupada: tenta de novo")
		w.sys.Seen(w.who, "Club")
		t.eq(w.sys.Ask(w.who, 400), nil, "apareceu: chega por hoje")
		t.eq(w.sys.Holds(w.who), true)
		w.visit()
		t.eq(w.sys.Holds(w.who), false, "na próxima visita, a vez é da nota rápida")
		w.look()
		for amount = 1, 5 do
			t.eq(w.sys.Ask(w.who, amount * 100), nil)
		end
		-- a nota rápida perguntou antes da segunda entrega: a visita é dela
		w = world(false, { rated = 0 })
		w.look()
		w.taken = true
		for amount = 1, 5 do
			t.eq(w.sys.Ask(w.who, amount * 100), nil, "a visita é da nota")
		end
	end
	-- do segundo convite em diante, a visita em que a nota rápida ainda tem a vez dela (Rated 0 ou 1 na chegada) é toda dela; a seguinte é que pode ter outro
	do
		for _, rated in { 0, 1 } do
			local w = world(false, { rated = rated, club = { Paid = false, Asked = 1, Liked = 0 } })
			w.look()
			for amount = 1, 5 do
				t.eq(w.sys.Ask(w.who, amount * 100), nil, "a nota ainda vem: nenhum outro (Rated " .. rated .. ")")
			end
			w.data.Rated = 2 -- ela apareceu e a pessoa respondeu, nesta visita
			t.eq(w.sys.Ask(w.who, 1e6), nil, "já teve um cartão nesta visita")
			w.visit()
			w.look()
			w.sys.Ask(w.who, 100)
			t.eq(w.sys.Ask(w.who, 200), "Club", "na próxima, sim")
		end
		-- o mesmo save, o mesmo malote, o Feedback de verdade do lado: nunca os dois na mesma entrega, nem na mesma visita
		local Feedback = t.require("ServerScriptService/Game/Feedback")
		local w = world(false, { rated = 0, play = 0 })
		for turn = 1, 9 do
			w.look()
			local rate = Feedback.Make({ Now = function() return w.now end, PlaceVersion = 1, Save = function() return w.data end, PlayTime = function() return w.play end, Held = function(who) return w.sys.Holds(who) end })
			local cards = 0
			for _ = 1, 8 do
				w.play += 90
				w.taken = rate.Took(w.who)
				local kind = w.sys.Ask(w.who, 100) -- (a ordem do Carry: o convite pergunta antes)
				local asks = rate.Ask(w.who, 100)
				t.check(not (asks and kind), "os dois na mesma entrega")
				if asks then
					rate.Seen(w.who)
					cards += 1
				elseif kind then
					w.sys.Seen(w.who, kind)
					cards += 1
				end
			end
			t.check(cards <= 1, "no máximo um cartãozinho por visita: " .. cards)
			t.check(turn > 1 or w.data.Club.Asked == 1 and w.data.Rated == 0, "na primeira visita, o convite")
			w.visit()
		end
		t.check(w.data.Rated == 2 and w.data.Club.Asked == 3 and w.data.Club.Liked == 2, "e todos tiveram a vez deles")
	end
	-- a tela não manda em nada: apareceu sem o servidor pedir
	do
		local w = world(false)
		w.sys.Seen(w.who, "Club")
		w.look()
		w.sys.Seen(w.who, "Like")
		w.sys.Seen(w.who, {})
		w.sys.Seen(w.who, nil)
		t.check(w.data.Club.Asked == 0 and w.data.Club.Liked == 0 and #w.logs == 0, "nada conta")
		w.sys.Ask(w.who, 100)
		w.sys.Ask(w.who, 100)
		w.sys.Seen(w.who, "Like")
		t.eq(w.data.Club.Liked, 0, "nem o outro cartão")
	end

	---------------------------------------------------------------- o servidor de verdade (Init): as perguntas certas, na hora certa, com limite de pedidos
	do
		local r = robloxOf(false)
		local calls, bonus, spent, logs, pushes = {}, {}, 0, {}, 0
		local data = { Tutorial = DONE, Rated = 2, Looks = { Cookies = 0, Own = {}, On = "" }, Club = { Paid = false, Asked = 0, Liked = 0 } }
		local who: any = { UserId = 7, Name = "Bia" }
		function who:IsInGroupAsync(id)
			table.insert(calls, { "IsInGroupAsync", self == who, id })
			local got = r.ask("Server")
			return if got == nil then error("503") else got
		end
		local registry: any = {
			Remotes = { Club = {} },
			Data = { Get = function() return { Data = data, CanSave = true, Final = false } end, PlayTimeNow = function() return 4000 end },
			RateLimit = { Allow = function(_, name, rate) spent += 1; return name == "Club" and rate == C.UseRate and spent <= 40 end },
			Bonus = { Add = function(name, fn) bonus[name] = fn end },
			Economy = { Push = function() pushes += 1 end },
			Analytics = { Log = function(_, event) table.insert(logs, event) end },
		}
		local Live = load({
			GroupService = { GetRolesInGroupAsync = function(_, id, group)
				table.insert(calls, { "GetRolesInGroupAsync", id, group })
				local got = r.ask("Role")
				return if got == nil then error("503") else { IsMember = got, Roles = {} }
			end },
			Task = { wait = function() return 0 end },
		}, registry)
		t.eq(Live.Ask(who, 100), nil, "antes do Init, nada quebra")
		Live.Init()
		t.check(type(bonus.Club) == "function", "a conta Club no Bonus")
		local remote = registry.Remotes.Club
		t.eq(remote.OnServerInvoke(who, "Out"), nil, "a tela olhou: não é do grupo")
		Live.Ask(who, 100)
		t.eq(Live.Ask(who, 100), "Club", "o convite")
		remote.OnServerInvoke(who, "Seen", "Club")
		t.eq(data.Club.Asked, 1)
		Live.State(who)
		bonus.Club(who, "Rob")
		t.eq(#calls, 0, "até aqui, nenhuma pergunta ao Roblox")
		r.kept.Server = nil
		r.join()
		local ok, got = remote.OnServerInvoke(who, "Take", true)
		t.check(ok == true and got.cookies == 3 and data.Looks.Cookies == 3, "entrou e ganhou")
		t.check(#calls == 1 and calls[1][1] == "IsInGroupAsync" and calls[1][2] == true and calls[1][3] == C.Group, "perguntou uma vez, do jeito certo")
		t.eq(bonus.Club(who, "Rob"), 1.05)
		t.check(pushes > 0 and table.find(logs, C.Event) ~= nil and table.find(logs, C.EventCard) ~= nil, "a tela nova e os registros")
		-- uma pergunta que dá erro não derruba nada, e a outra é feita com o número da pessoa e o do grupo
		Live.OnPlayerRemoving(who)
		r.kept, calls = { Server = false }, {}
		t.eq(remote.OnServerInvoke(who, "Member"), true, "a segunda chance")
		t.check(calls[2][1] == "GetRolesInGroupAsync" and calls[2][2] == 7 and calls[2][3] == C.Group, "com quem e em que grupo")
		Live.OnPlayerRemoving(who)
		r.kept, r.down, calls = {}, 999, {}
		t.eq((remote.OnServerInvoke(who, "Member")), false, "o Roblox fora do ar: não")
		t.eq(#calls, 2 * C.Tries, "com as tentativas contadas")
		for _, odd in { {}, 5, true, "Pay", "" } do
			t.eq(remote.OnServerInvoke(who, odd, odd), nil, "pedido que não existe")
		end
		spent = 40
		t.eq(remote.OnServerInvoke(who, "Take", true), nil, "passou do limite de pedidos")
	end
	-- desligado: nada liga
	do
		C.On = false
		local bonus = 0
		local registry: any = { Remotes = { Club = {} }, Bonus = { Add = function() bonus += 1 end } }
		local Off = load({}, registry)
		Off.Init()
		t.check(bonus == 0 and Off.State({}) == nil and Off.Ask({}, 100) == nil, "Config.Club.On = false: sem bônus, sem faixa, sem cartão")
		t.eq(registry.Remotes.Club.OnServerInvoke({}, "Take", true), nil, "e o remoto responde nada")
		C.On = true
	end
	t.eq(#warned, 0, "nenhum aviso: " .. table.concat(warned, " | "))

	---------------------------------------------------------------- as ligações e os textos
	do
		local function has(path: string, text: string, why: string)
			t.check(string.find(t.readFile("avenida/src/" .. path), text, 1, true) ~= nil, why .. " (" .. path .. ")")
		end
		has("ServerScriptService/Game/Data.luau", "Club = { Paid = false, Asked = 0, Liked = 0 }", "o campo do save")
		has("ServerScriptService/Game/Remotes.luau", 'Remotes.Club = make("RemoteFunction", "Club")', "o remoto")
		has("ServerScriptService/Game/Economy.luau", "Registry.Club.State(player)", "a tela sabe pelo State")
		has("ServerScriptService/Main.server.luau", 'table.insert(SYSTEMS, "Club")', "o servidor liga")
		local carry = t.readFile("avenida/src/ServerScriptService/Game/Carry.luau")
		local rate, club = string.find(carry, "Registry.Feedback.Ask, player", 1, true), string.find(carry, "Registry.Club.Ask(player", 1, true)
		t.check(rate ~= nil and club ~= nil and club < rate, "a entrega pergunta, antes da nota rápida: quem perguntou primeiro fica com a visita")
		has("ServerScriptService/Game/Club.luau", "Registry.Feedback.Took(player)", "e cada um sabe do outro")
		has("ServerScriptService/Game/Feedback.luau", "Registry.Club.Holds(player)", "e cada um sabe do outro")
		-- nada mais no servidor pergunta pelo grupo: seria a primeira pergunta, com o "não" guardado
		for _, name in { "Carry", "Economy", "Data", "Gifts", "Friends", "Bonus", "Analytics", "Feedback" } do
			local text = t.readFile("avenida/src/ServerScriptService/Game/" .. name .. ".luau")
			t.check(string.find(text, "InGroup", 1, true) == nil, name .. " não pergunta pelo grupo")
		end
		-- os textos: nas duas línguas, sem prêmio por like, sem pressa, sem link nem Discord
		local WORDS = { "discord", "http", "www", "rápido", "corra", "só hoje", "última chance", "hurry", "only today", "last chance", "now!" }
		for _, lang in { "pt", "en" } do
			local n = 0
			for key, text in Strings[lang] do
				if string.sub(key, 1, 5) == "CLUB_" or string.sub(key, 1, 5) == "LIKE_" then
					n += 1
					t.check(Strings.pt[key] ~= nil and Strings.en[key] ~= nil, key .. " nas duas línguas")
					for _, word in WORDS do
						t.check(string.find(string.lower(text), word, 1, true) == nil, `{lang} {key}: "{word}"`)
					end
				end
				if string.sub(key, 1, 5) == "LIKE_" then
					for _, word in { "biscoito", "treat", "%", "ganh", "get ", "win", "prêmio", "prize", "bônus", "bonus" } do
						t.check(string.find(string.lower(text), word, 1, true) == nil, `o like não promete nada: {lang} {key}`)
					end
				end
			end
			t.check(n >= 10, lang .. ": os textos existem")
		end
		t.eq(Strings.pt.LIKE_ASK .. " " .. Strings.pt.LIKE_SAY, "CURTIU? DEIXA O SEU LIKE NA PÁGINA DO JOGO!", "a frase combinada")
		t.eq(Strings.pt.LIKE_OK, "BELEZA!")
		t.eq(Strings.pt.CLUB_STRIP, "PRESENTE DA COMUNIDADE")
	end
end
