-- O AMANHÃ na tela: a vez de cada um quando a pessoa volta num dia novo, onde os cartões ficam e as ligações de cada módulo
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local HudLayout = t.require("ReplicatedStorage/Shared/HudLayout")
	local Fit = t.require("ReplicatedStorage/Shared/RateRules").Fit
	local R = t.require("ReplicatedStorage/Shared/TomorrowRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local T, U = Config.Tomorrow, Config.UI.Tomorrow

	-- a fila da volta, com tudo ligado ao mesmo tempo ------------------------------------------------------------------------------
	local gap = T.Back.Gap
	local all = R.Arrival({ Night = 5000, Stamp = 100, Mala = 2, Noel = true, Wanted = true })
	t.eq(table.concat(all, " "), "Night Stamp Mala Noel Wanted", "o maior na frente; depois, um por vez")
	do
		local q = R.Queue(true)
		t.eq(R.Next(q, all, 0), "Night", "o primeiro")
		for _, id in { "Stamp", "Mala", "Noel" } do
			t.eq(R.May(q, all, id, 0), false, id .. " espera")
		end
		t.eq(R.May(q, all, "Night", 0), true, "o cofre da noite abre")
		t.eq(R.May(q, all, "Presente", 0), true, "quem não está na fila não é com ela")
		R.Came(q, "Night", 10)
		t.eq(q.First, "Night", "quem disse VOCÊ VOLTOU!")
		t.eq(R.Next(q, all, 10 + gap - 1), nil, "um respiro")
		t.eq(R.May(q, all, "Stamp", 10 + gap - 1), false, "ninguém fura a fila")
		R.Came(q, "Night", 30) -- fechou agora: o respiro conta daqui
		t.eq(R.Next(q, all, 30 + gap - 1), nil, "conta de quando fechou")
		t.eq(R.Next(q, all, 30 + gap), "Stamp", "agora o carimbo")
		R.Came(q, "Stamp", 40) -- a pessoa tocou na linha antes da hora
		t.eq(R.May(q, all, "Stamp", 40), true, "chamou: ele abre")
		t.eq(q.First, "Night", "o primeiro é um só")
		R.Came(q, "Mala", 41)
		t.eq(R.Next(q, all, 41 + gap), "Noel", "quem já veio sai da vez")
		t.eq(R.May(q, all, "Mala", 42), true, "e outra mala que abrir depois avisa na hora, como em qualquer dia")
		R.Came(q, "Noel", 200)
		R.Came(q, "Wanted", 200)
		t.eq(R.Next(q, all, 9999), nil, "acabou a fila")
	end
	do -- num dia comum não há fila: cada um abre como sempre abriu
		local q = R.Queue(false)
		for _, id in all do
			t.eq(R.May(q, all, id, 0), true, "dia comum: " .. id)
		end
	end
	do -- a visita inteira, com quatro que se abrem sozinhos e ficam 12 s na tela: nunca dois juntos, na ordem, com o respiro entre eles
		local q, open, till, said = R.Queue(true), nil, 0, {}
		local left = table.clone(all)
		for now = 0, 900 do
			if open and now >= till then
				R.Came(q, open, now)
				table.remove(left, table.find(left, open) :: number) -- fechou: já pegou
				open = nil
			end
			for _, id in { "Noel", "Mala", "Stamp", "Night" } do -- na pior ordem
				if table.find(left, id) and not q.Came[id] and open == nil and R.May(q, left, id, now) then
					open, till = id, now + 12
					R.Came(q, id, now)
					table.insert(said, id .. now)
				end
			end
		end
		t.eq(table.concat(said, " "), string.format("Night0 Stamp%d Mala%d Noel%d", 12 + gap, 24 + 2 * gap, 36 + 3 * gap), "um por vez")
	end

	do -- sem o cofre nem o carimbo, quem diz "VOCÊ VOLTOU!" é um cartão pequeno: a mala e o Noel esperam por ele, e quem não tem nada também o vê
		local q = R.Queue(true)
		for _, list in { { "Mala", "Noel" }, { "Noel" }, { "Wanted" }, {} } do
			t.eq(R.Small(R.Next(q, list, 0)), true, "cartão pequeno com " .. #list)
			t.eq(R.Over(q, list, 0, true), false, "a chegada não acaba antes do VOCÊ VOLTOU!, com " .. #list)
		end
		t.eq(R.Small(R.Next(q, { "Stamp", "Noel" }, 0)), false, "com o carimbo, é ele quem diz")
		t.eq(R.May(q, { "Mala", "Noel" }, "Mala", 0, true), false, "o aviso da mala espera o cartão")
		t.eq(R.May(q, { "Noel" }, "Noel", 0, true), false, "o do Noel também")
		t.eq(R.May(q, { "Night", "Noel" }, "Night", 0, true), true, "o cofre da noite não: é ele quem diz")
		t.eq(R.May(q, { "Noel" }, "Noel", 130, false), true, "a tela não ficou livre a tempo: passou a hora de saudar, e o aviso sai")
		R.Came(q, "Hello", 5)
		t.eq(R.Over(q, {}, 4 + gap, false), false, "o respiro do cartão pequeno")
		t.eq(R.Over(q, {}, 5 + gap, false), true, "e a chegada acaba")
	end

	-- onde ficam: dentro da tela, fora do meio, e nunca em cima do que se toca ou se lê -----------------------------------------------
	local cards = {
		bilhete = { U.Note.W, U.Peek + U.Note.Head + 3 * U.Note.Row + U.Note.Foot }, mala = { U.Case.W, U.Peek + U.Case.H }, volta = { U.Hello.W, U.Peek + U.Hello.H + U.Hello.Line + 12 },
	}
	local function box(q: any): { number }
		return { q.X, q.Y, q.X + q.W, q.Y + q.H }
	end
	for _, q in {
		{ 812, 375, true }, { 667, 375, true }, { 740, 360, true }, { 640, 360, true }, { 844, 390, true }, { 932, 430, true }, { 375, 812, true }, { 390, 844, true }, { 360, 740, true }, { 1024, 768, true }, { 768, 1024, true }, { 1280, 720, false }, { 1366, 768, false },
		{ 1920, 1080, false },
	} do
		local w, h, touch = q[1], q[2], q[3]
		local k = math.clamp(math.min(w / 1280, h / 720), Config.UI.Scale.Min, Config.UI.Scale.Max)
		local s = { W = w, H = h, Touch = touch, Scale = k, Inset = Config.UI.TopInset, Dock = HudLayout.Slot(touch, k), DockW = HudLayout.DockWidth(6, touch, k) }
		local at = HudLayout.Of(s)
		local taken: { [string]: { number } } = {
			armas = box(at.Dock), dinheiro = box(at.Stats), rota = { w / 2 - Config.Route.Card.W * k / 2, at.CenterTop, w / 2 + Config.Route.Card.W * k / 2, at.CenterTop + Config.Route.Card.H * k },
			menu = { at.Menu.X, at.Menu.Y, at.Menu.X + at.Menu.W, at.Row.Y + at.Row.H }, -- com o nome embaixo
			-- a LOJA, do lado dele, só dá o lugar dela no celular estreito (o Hud a esconde enquanto o cartão está ali)
			loja = if touch and w < 750 then nil else { at.Store.X, at.Store.Y, at.Store.X + at.Store.W, at.Row.Y + at.Row.H },
		}
		if touch then
			taken.atacar, taken.dedos = box(HudLayout.Attack(s)), box(HudLayout.Thumbs(s))
		end
		for what, size in cards do
			local x, y, out, less = Fit(s, size[1], size[2])
			local cw, ch = size[1] * k * less, size[2] * k * less
			local name = string.format("%s em %d x %d", what, w, h)
			t.check(less > 0.84, "ainda dá para ler: " .. name .. " " .. less)
			t.check(less == 1 or math.min(w, h) < 380, "só o celular pequeno encolhe: " .. name .. " " .. less)
			t.check(x >= 0 and y >= 0 and x + cw <= w and y + ch <= h, "cabe inteiro: " .. name .. string.format(" (%d, %d a %d, %d)", x, y, x + cw, y + ch))
			t.check(w < h or x + cw <= w / 2 - 20 * k or x >= w * 0.55, "o meio fica livre: " .. name)
			t.check(out >= w or out + cw <= 0, "entra e sai pelo lado: " .. name)
			for other, z in taken do
				t.check(not (x < z[3] and z[1] < x + cw and y < z[4] and z[2] < y + ch), "em cima de " .. other .. ": " .. name .. string.format(" (%d, %d a %d, %d)", x, y, x + cw, y + ch))
			end
		end
	end

	-- a faixa pendurada no quadro de missões: só onde ela cabe entre a moldura e o fim da tela (tablet, monitor grande e celular em pé). A janela cresceu
	-- para mostrar a fila dos dias, e no celular deitado e na tela baixa quem conta o amanhã é a folhinha dele, dentro da página ------------------------------------
	for _, q in { { 812, 375, false }, { 667, 375, false }, { 1280, 720, false }, { 1920, 1080, true }, { 1024, 768, true }, { 375, 812, true }, { 390, 844, true }, { 768, 1024, true } } do
		local w, h = q[1], q[2]
		local k = math.clamp(math.min(w / 1280, h / 720), Config.UI.Scale.Min, Config.UI.Scale.Max)
		local tall = h > w
		local panel = math.min(if tall then Config.UI.Phone.TallH else Config.UI.Phone.H, Config.UI.Panel.MaxHeightFrac * h / k)
		local under = (h / k - panel) / 2 - Config.UI.Panel.Low -- a janela fica um pouco abaixo do meio
		t.eq((if tall then U.Strip.HTall else U.Strip.H) - U.Strip.Over <= under, q[3], string.format("a faixa cabe em %d x %d? sobram %d", w, h, under))
	end

	-- os textos curtos --------------------------------------------------------------------------------------------------------------
	for _, lang in { "pt", "en" } do
		for _, key in { "BACK_TITLE", "BACK_DAY", "BACK_NOEL", "TOMORROW_TITLE", "TOMORROW_OPENS", "TOMORROW_UP_TO", "TOMORROW_NIGHT", "TOMORROW_NIGHT_SAY", "TOMORROW_TURN", "TOMORROW_GIFT_Natal", "TOMORROW_GIFT_Carimbo", "NEXT_NIGHT_NAME", "NEXT_WANTED" } do
			local text = Strings[lang][key]
			t.check(type(text) == "string" and #text > 0 and #text <= 32, lang .. " " .. key)
		end
	end

	-- as ligações -------------------------------------------------------------------------------------------------------------------
	local function code(path: string): string -- o caminho inteiro a partir de src: a conferência no Roblox embute os arquivos que acha escritos aqui
		return (string.gsub(t.readFile("avenida/src/" .. path), "%-%-[^\n]*", ""))
	end
	local main = code("StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	local function before(a: string, b: string, why: string)
		local x, y = string.find(main, a, 1, true), string.find(main, b, 1, true)
		t.check(x ~= nil and y ~= nil and (x :: number) < (y :: number), why)
	end
	before("pcall(Tomorrow.SetSnapshot, snapshot)", "NightCard.SetSnapshot(snapshot)", "o dia novo é sabido antes de o cofre da noite entrar na fila")
	before("pcall(Tomorrow.SetSnapshot, snapshot)", "Missions.SetSnapshot(snapshot)", "e antes do cartão de carimbos")
	before("Tomorrow.Delivered(data)", "RateCard.Delivered(data)", "a mala do amanhã na frente da nota rápida")
	before("RateCard.Delivered(data)", "Tomorrow.Note()", "a nota, uma vez na vida, na frente do bilhete")
	before("Tomorrow.Note()", "StoreOffer.Delivered(amount)", "e a oferta da loja por último")
	for name, words in {
		["StarterPlayer/StarterPlayerScripts/NightCard.luau"] = { "NightCard.Gate.May()", "gate.First()", "gate.Open(shell.Panel)" },
		["StarterPlayer/StarterPlayerScripts/Missions.luau"] = { "gate.May()", "gate.Calm()", "gate.Open(board.Panel)" },
		["StarterPlayer/StarterPlayerScripts/Natal.luau"] = { "Natal.Gate.May()", "Natal.Gate.Open(nil)" },
		["StarterPlayer/StarterPlayerScripts/Malas.luau"] = { "Malas.Gate.May()", "Malas.Gate.Open(nil)" },
		["StarterPlayer/StarterPlayerScripts/MissionBoard.luau"] = { "MissionBoard.Foot", "T.Over > under then", "day.Tomorrow then Locale.T(\"TOMORROW_TITLE\")", "pcall(hang, open.Panel, not flat)" },
		["StarterPlayer/StarterPlayerScripts/TomorrowCard.luau"] = { '"AvenidaAmanha"', "ScreenTurn.Left(TomorrowCard.Name)" },
		["StarterPlayer/StarterPlayerScripts/Tomorrow.luau"] = { "ScreenTurn.Rested()", "Rules.Idle(queue, order()", "not gui:FindFirstChild(TomorrowCard.Name)", "given ~= before", "parts.Board.Noel = function()" },
		["StarterPlayer/StarterPlayerScripts/StoreOffer.luau"] = { "AvenidaAmanha", "ScreenTurn.Left(NAME)", "not ScreenTurn.Rested(NAME)" },
		["StarterPlayer/StarterPlayerScripts/RateCard.luau"] = { "AvenidaAmanha", "ScreenTurn.Left(NAME)", "not ScreenTurn.Rested(NAME)" },
		["StarterPlayer/StarterPlayerScripts/NextSources.luau"] = { "tomorrow.Prizes" },
	} do
		local text = code(name)
		for _, word in words do
			t.check(string.find(text, word, 1, true) ~= nil, name .. ": " .. word)
		end
	end
end
