-- A NOTA RÁPIDA (o cartãozinho de 5 estrelas): quando aparece, que nunca volta, para onde vai a nota e onde ele fica na tela
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local HudLayout = t.require("ReplicatedStorage/Shared/HudLayout")
	local R = t.require("ReplicatedStorage/Shared/RateRules")
	local Feedback = t.require("ServerScriptService/Game/Feedback")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local C = Config.UI.Rate

	-- quando: depois de 6 minutos somados, numa entrega boa, e só para quem nunca respondeu nem viu duas vezes
	do
		t.eq(C.After, 360, "6 minutos")
		t.eq(C.Stay, 12, "some em 12 s")
		t.eq(R.Asks(0, 359, true), false, "antes dos 6 minutos, não")
		t.eq(R.Asks(0, 360, true), true, "com 6 minutos, sim")
		t.eq(R.Asks(0, 9999, false), false, "a entrega foi fraca: não")
		t.eq(R.Asks(1, 9999, true), true, "viu uma vez e não respondeu: mais uma")
		t.eq(R.Asks(2, 9999, true), false, "respondeu ou viu duas vezes: nunca mais")
		for _, odd in { 3, -1, 0.5, 0 / 0, "0", true, {} } do
			t.eq(R.Asks(odd, 9999, true), false, "save estranho: não pergunta")
		end
		t.eq(R.Asks(nil, 9999, true), false, "sem o campo (o save não carregou): não pergunta")
		t.eq(R.Asks(0, 0 / 0, true), false, "tempo estranho: não")
		t.eq(R.Seen(0), 1, "apareceu a primeira vez")
		t.eq(R.Seen(1), 2, "apareceu a segunda: acabou")
		t.eq(R.Seen(2), 2, "não desce")
	end

	-- a entrega boa: pelo menos a média das outras desta visita; a primeira vale
	do
		local visit = { Count = 0, Sum = 0 }
		t.eq(R.Good(visit, 100), true, "a primeira vale")
		t.eq(R.Good(visit, 100), true, "igual à média vale")
		t.eq(R.Good(visit, 60), false, "abaixo da média, não")
		t.eq(R.Good(visit, 300), true, "acima, vale")
		t.eq(visit.Count, 4, "conta todas")
		t.eq(visit.Sum, 560, "e soma todas")
		for _, odd in { 0, -5, 0 / 0, math.huge, "9", nil } do
			t.eq(R.Good(visit, odd), false, "valor estranho não vale")
		end
		t.eq(visit.Count, 4, "nem entra na conta")
	end

	-- o servidor de mentira: um save, um relógio, um DataStore e as visitas
	local function world(rated: any, play: number)
		local w: any = { save = { Rated = rated }, now = 1700000000, play = play, writes = {}, later = {}, open = true, who = { UserId = 11 } }
		function w.visit() -- entra (ou volta) num servidor
			w.later = {}
			w.sys = Feedback.Make({
				Store = { SetAsync = function(_, key, value)
					if w.down then
						error("503")
					end
					table.insert(w.writes, { key = key, value = value })
				end },
				Now = function() return w.now end, PlaceVersion = 7, Log = function() end,
				Save = function() return if w.open then w.save else nil end,
				PlayTime = function() return w.play end,
				Later = function(seconds, fn) table.insert(w.later, { at = seconds, fn = fn }) end,
				Held = function() return w.held == true end,
			})
			return w.sys
		end
		w.visit()
		return w
	end

	-- a visita já é do convite da comunidade (Game/Club): a nota rápida fica para outra, sem perder a conta das entregas
	do
		local w = world(0, 9999)
		t.eq(w.sys.Took(w.who), false, "não perguntou nada ainda")
		w.held = true
		t.eq(w.sys.Ask(w.who, 100), nil)
		w.held = false
		t.eq(w.sys.Ask(w.who, 50), nil, "a de 100 contou: 50 é fraca")
		t.eq(w.sys.Took(w.who), false)
		t.eq(w.sys.Ask(w.who, 100), true)
		t.eq(w.sys.Took(w.who), true, "perguntou: a visita é dela")
		w.visit()
		t.eq(w.sys.Took(w.who), false)
	end

	-- a primeira visita: pergunta, aparece, a pessoa não liga. Nesta visita não volta; na próxima, só mais uma; depois, nunca
	do
		local w = world(0, 359)
		t.eq(w.sys.Ask(w.who, 100), nil, "cedo demais")
		w.play = 400
		t.eq(w.sys.Ask(w.who, 200), true, "agora sim")
		t.eq(w.save.Rated, 0, "pedir não é aparecer: a tela pode estar ocupada")
		t.eq(w.sys.Ask(w.who, 300), true, "não apareceu: a próxima entrega boa tenta de novo")
		w.sys.Seen(w.who)
		t.eq(w.save.Rated, 1, "apareceu")
		w.sys.Seen(w.who)
		t.eq(w.save.Rated, 1, "a mesma tela não conta duas vezes")
		t.eq(w.sys.Ask(w.who, 9000), nil, "nesta visita não volta")
		w.sys.Leave(w.who)
		t.eq(#w.writes, 0, "sem resposta não grava nada")
		w.visit()
		t.eq(w.sys.Ask(w.who, 10), true, "na próxima visita, mais uma")
		w.sys.Seen(w.who)
		t.eq(w.save.Rated, 2, "viu duas vezes: acabou")
		for _ = 1, 5 do
			w.sys.Leave(w.who)
			w.visit()
			t.eq(w.sys.Ask(w.who, 1e6), nil, "nunca mais volta")
		end
		t.eq(#w.writes, 0, "e nada foi gravado")
	end

	-- tocou 4 ou 5: a nota vai na hora, no formato da opinião, com o texto vazio, e nunca mais pergunta
	for _, stars in { 4, 5 } do
		local w = world(0, 400)
		w.sys.Ask(w.who, 100)
		w.sys.Seen(w.who)
		w.sys.Stars(w.who, stars)
		t.eq(#w.writes, 1, "gravou")
		local one = w.writes[1]
		t.eq(one.key, "1700000000_11", "a mesma chave da opinião")
		local names = {}
		for name in one.value do
			table.insert(names, name)
		end
		table.sort(names)
		t.eq(table.concat(names, " "), "at placeVersion stars text userId", "o formato não mudou")
		t.eq(one.value.stars, stars)
		t.eq(one.value.text, "", "texto vazio")
		t.eq(w.save.Rated, 2, "respondeu")
		w.sys.Stars(w.who, 1)
		t.eq(#w.writes, 1, "uma nota só")
		w.sys.Leave(w.who)
		w.visit()
		t.eq(w.sys.Ask(w.who, 1e6), nil, "respondeu: nunca mais")
	end

	-- 1 a 3: a nota espera o texto. Escreveu: vai uma opinião só, com o texto; desistiu, ou saiu do jogo: vai a nota sozinha
	do
		local w = world(0, 400)
		w.sys.Ask(w.who, 100)
		w.sys.Seen(w.who)
		w.sys.Stars(w.who, 2)
		t.eq(#w.writes, 0, "espera o que ela quer contar")
		t.eq(w.save.Rated, 2, "mas já respondeu")
		w.now += 40
		t.eq(w.sys.Submit(w.who, 3, "falta um cachorro"), true, "o painel manda")
		t.eq(#w.writes, 1, "uma só")
		t.eq(w.writes[1].value.stars, 3, "a nota do painel")
		t.eq(w.writes[1].value.text, "falta um cachorro")
		w.later[1].fn()
		w.sys.Leave(w.who)
		t.eq(#w.writes, 1, "a nota guardada não vai de novo")

		w = world(1, 400)
		w.sys.Ask(w.who, 100)
		w.sys.Seen(w.who)
		w.sys.Stars(w.who, 1)
		t.eq(w.later[1].at, C.Hold, "o tempo de escrever")
		w.later[1].fn()
		t.eq(#w.writes, 1, "não escreveu: a nota vai sozinha")
		t.eq(w.writes[1].value.stars, 1)
		w.sys.Leave(w.who)
		t.eq(#w.writes, 1, "uma vez só")

		w = world(0, 400)
		w.sys.Ask(w.who, 100)
		w.sys.Seen(w.who)
		w.sys.Stars(w.who, 3)
		w.sys.Leave(w.who)
		t.eq(#w.writes, 1, "saiu do jogo: a nota não se perde")
		w.later[1].fn()
		t.eq(#w.writes, 1, "nem se repete")
	end

	-- o painel falhou (DataStore fora do ar): a nota continua guardada para depois
	do
		local w = world(0, 400)
		w.sys.Ask(w.who, 100)
		w.sys.Seen(w.who)
		w.sys.Stars(w.who, 2)
		w.down = true
		t.eq(w.sys.Submit(w.who, 2, "oi"), false, "não gravou")
		w.down = false
		w.sys.Leave(w.who)
		t.eq(#w.writes, 1, "a nota foi na saída")
	end

	-- quem mandou a opinião pelo botão de sempre não precisa do cartãozinho
	do
		local w = world(0, 100)
		t.eq(w.sys.Submit(w.who, 5, ""), true)
		t.eq(w.save.Rated, 2, "já deu a opinião")
		w.play = 9999
		t.eq(w.sys.Ask(w.who, 1e6), nil, "não pergunta")
		local bad = world(0, 100)
		bad.sys.Submit(bad.who, 9, "")
		t.eq(bad.save.Rated, 0, "opinião recusada não conta")
	end

	-- a tela não manda em nada: nota sem o cartão ter aparecido, nota torta, save que não carregou
	do
		local w = world(0, 9999)
		w.sys.Stars(w.who, 5)
		w.sys.Seen(w.who)
		t.eq(#w.writes, 0, "sem o servidor perguntar, nada")
		t.eq(w.save.Rated, 0)
		w.sys.Ask(w.who, 100)
		w.sys.Stars(w.who, 5)
		t.eq(#w.writes, 0, "ainda não apareceu")
		w.sys.Seen(w.who)
		for _, odd in { 0, 6, 2.5, 0 / 0, "5", {}, true } do
			w.sys.Stars(w.who, odd)
		end
		w.sys.Stars(w.who, nil)
		t.eq(#w.writes, 0, "nota torta não vale")
		t.eq(w.save.Rated, 1, "nem conta como resposta")
		w.sys.Stars(w.who, 4)
		t.eq(#w.writes, 1, "a boa vale")
		local closed = world(0, 9999)
		closed.open = false
		t.eq(closed.sys.Ask(closed.who, 100), nil, "o save não carregou: não pergunta")
		closed.sys.Seen(closed.who)
		closed.sys.Leave(closed.who)
		t.eq(closed.save.Rated, 0)
	end

	-- as opiniões de sempre continuam iguais sem nada disto (o Make antigo)
	do
		local wrote = 0
		local old = Feedback.Make({ Store = { SetAsync = function() wrote += 1 end }, Now = function() return 5 end, PlaceVersion = 1 })
		t.eq(old.Submit({ UserId = 1 }, 5, "oi"), true)
		t.eq(wrote, 1)
		t.eq(old.Ask({ UserId = 1 }, 100), nil, "sem o save não pergunta")
	end

	-- a carinha de cada nota
	do
		t.eq(#R.Faces, 5)
		for _, face in R.Faces do
			t.check(string.match(face, "^cara_[1-4]$") ~= nil, face)
		end
	end

	-- o lugar: dentro da tela, cada estrela com o tamanho do dedo, nunca em cima dos botões, do dinheiro, das armas, da rota nem da fuga; e com a tela
	-- deitada o meio fica livre
	do
		local U = Config.UI
		local E, Route = U.Escape, Config.Route.Card
		local function box(q: any): { number }
			return { q.X, q.Y, q.X + q.W, q.Y + q.H }
		end
		local screens = {
			{ 812, 375, true }, { 750, 381, true }, { 667, 375, true }, { 740, 360, true }, { 640, 360, true }, { 844, 390, true }, { 932, 430, true }, { 390, 844, true }, { 360, 740, true }, { 430, 932, true },
			{ 1024, 768, true }, { 1375, 1032, true }, { 768, 1024, true }, { 1280, 720, false }, { 1366, 768, false }, { 1920, 1080, false },
		}
		for _, q in screens do
			local w, h, touch = q[1], q[2], q[3]
			local k = math.clamp(math.min(w / U.Scale.RefW, h / U.Scale.RefH), U.Scale.Min, U.Scale.Max)
			local s = { W = w, H = h, Touch = touch, Scale = k, Inset = U.TopInset, Dock = HudLayout.Slot(touch, k), DockW = HudLayout.DockWidth(6, touch, k) }
			local at = HudLayout.Of(s)
			local taken: { [string]: { number } } = {
				armas = box(at.Dock),
				dinheiro = { at.Stats.X, at.Stats.Y + at.Stats.H - (if touch then U.Hud.Touch.MoneyH else U.Hud.MoneyH) * k, at.Stats.X + at.Stats.W, at.Stats.Y + at.Stats.H },
				velocidade = { at.Stats.X, at.Stats.Y, at.Stats.X + 130 * k, at.Stats.Y + at.Stats.H / 2 },
				rota = { w / 2 - Route.W * k / 2, at.CenterTop, w / 2 + Route.W * k / 2, at.CenterTop + Route.H * k },
				-- o MENU com o nome embaixo. A LOJA, do lado, só dá o lugar dela no celular estreito (o Hud a esconde enquanto o cartão está ali)
				menu = { at.Menu.X, at.Menu.Y, at.Menu.X + at.Menu.W, at.Row.Y + at.Row.H },
				loja = if touch and w < 700 then nil else { at.Store.X, at.Store.Y, at.Store.X + at.Store.W, at.Row.Y + at.Row.H },
			}
			if touch then
				taken.atacar = box(HudLayout.Attack(s))
				taken.dedos = box(HudLayout.Thumbs(s))
			end
			local right, low, tall = HudLayout.Escape(s)
			local b = k * (if touch then E.TouchMul else 1)
			local long, side = (E.Size * 3 + E.Gap * 2) * b, E.Size * b
			taken.fuga = { w - right - (if tall then side else long), h - low - (if tall then long else side), w - right, h - low }
			local name = w .. " x " .. h
			local spot = R.Spot(s)
			local card = { spot.X, spot.Y, spot.X + spot.W, spot.Y + spot.H }
			t.check(spot.Star * k >= (if touch then U.Touch.MinPx else 40), "a estrela cabe no dedo em " .. name .. ": " .. spot.Star * k)
			t.check(card[1] >= 0 and card[2] >= (if touch then U.TopInset else 0) and card[3] <= w and card[4] <= h, "o cartão cabe inteiro em " .. name)
			t.check(w < h or card[3] <= w / 2 - 20 * k or card[1] >= w * 0.55, "o meio da tela fica livre em " .. name)
			t.check(spot.Out >= w or spot.Out + spot.W <= 0, "entra e sai pelo lado, de fora da tela, em " .. name)
			for what, z in taken do
				t.check(not (card[1] < z[3] and z[1] < card[3] and card[2] < z[4] and z[2] < card[4]), "a nota em cima de " .. what .. " em " .. name)
			end
		end
	end

	-- os textos, nas duas línguas; e nada de prêmio por nota
	do
		for _, key in { "RATE_ASK", "RATE_THANKS", "RATE_MORE" } do
			for _, lang in { "pt", "en" } do
				local text = Strings[lang][key]
				t.check(type(text) == "string" and #text > 0 and #text <= 16, lang .. " " .. key)
			end
		end
		t.eq(Strings.pt.RATE_ASK, "TÁ GOSTANDO?")
		t.eq(Strings.pt.RATE_THANKS, "VALEU!")
		t.eq(Strings.pt.RATE_MORE, "O QUE FALTA?")
		local server = t.readFile("avenida/src/ServerScriptService/Game/Feedback.luau")
		for _, word in { "Wallet", "Economy", "Give(" } do
			t.check(string.find(server, word, 1, true) == nil, "a nota não dá prêmio: " .. word)
		end
	end

	-- as ligações: o servidor pergunta na entrega, e a tela só entra na vez dela
	do
		local function has(path: string, text: string, why: string)
			t.check(string.find(t.readFile("avenida/src/" .. path), text, 1, true) ~= nil, why .. " (" .. path .. ")")
		end
		has("ServerScriptService/Game/Data.luau", "Rated = 0", "o campo do save")
		has("ServerScriptService/Game/Remotes.luau", 'Remotes.Rate = make("RemoteEvent", "Rate")', "o remoto")
		has("ServerScriptService/Game/Carry.luau", "Registry.Feedback.Ask", "a entrega pergunta")
		has("StarterPlayer/StarterPlayerScripts/ClientMain.client.luau", "RateCard", "a tela liga o cartão")
		has("StarterPlayer/StarterPlayerScripts/RateCard.luau", "ScreenTurn.Free", "a vez das telas")
		has("StarterPlayer/StarterPlayerScripts/StoreOffer.luau", "AvenidaRate", "a oferta da loja não entra em cima dele")
	end
end
