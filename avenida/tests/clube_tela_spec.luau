--[[
	A comunidade e o like na tela (StarterPlayerScripts/Club, ClubCard, ClubStrip, GiftPanel, RateCard e ScreenTurn de verdade, em tools/preview/telas), com o
	servidor de verdade (Game/Club.Make) do outro lado do remoto. O Roblox de mentira guarda uma resposta para a tela e outra para o servidor, como o real: a
	janela do grupo só limpa a da tela. O desenho em si é conferido por foto.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local HudLayout = t.require("ReplicatedStorage/Shared/HudLayout")
	local C, U = Config.Club, t.require("ReplicatedStorage/Shared/ClubLook").Card
	local DONE = Config.Tutorial.Steps + 1
	local STATUS = roblox.Enum.GroupMembershipStatus
	local NAME = "AvenidaClube"

	local Server = luau.load(t.readFile("avenida/src/ServerScriptService/Game/Club.luau"), {
		debugName = "Club",
		environment = setmetatable({
			script = { Parent = { Registry = "Registry" } },
			game = { GetService = function() return { Shared = setmetatable({}, { __index = function(_, name) return name end }) } end },
			require = function(name) return if name == "Registry" then {} else t.require("ReplicatedStorage/Shared/" .. name) end,
			warn = function() end,
		}, { __index = getfenv() }) :: any,
	})()

	local function screenOf(view: any, touch: boolean): any
		local k = math.clamp(math.min(view.X / Config.UI.Scale.RefW, view.Y / Config.UI.Scale.RefH), Config.UI.Scale.Min, Config.UI.Scale.Max)
		return { W = view.X, H = view.Y, Touch = touch, Scale = k, Inset = Config.UI.TopInset, Dock = HudLayout.Slot(touch, k), DockW = HudLayout.DockWidth(6, touch, k) }
	end

	-- x: member = já é do grupo; click = o que a pessoa faz na janela do Roblox ("Join" por padrão); step, rated, play, club = o save dela; lang, size, motion
	local function new(given: any?): any
		local x = given or {}
		local w = Telas(t.readFile, { lang = x.lang or "pt", motion = x.motion, pictures = { "comunidade", "curtir", "biscoito_ouro" } })
		w.view = roblox.Vector2.new(table.unpack(x.size or { 844, 390 }))
		w.services.Workspace.CurrentCamera.ViewportSize = w.view
		local touch = w.view.X < 1100
		w.services.UserInputService.TouchEnabled = touch
		w.member, w.kept, w.asks, w.prompts, w.confetti, w.click = x.member == true, {}, { Tela = 0, Servidor = 0, Cargo = 0 }, 0, 0, x.click or "Join"
		w.mute = x.mute or 0
		-- o Roblox: uma guarda por lado
		local function answer(side: string): boolean
			w.asks[side] += 1
			if w.kept[side] == nil then
				w.kept[side] = w.member
			end
			return w.kept[side]
		end
		w.player.IsInGroupAsync = function(_, id)
			t.eq(id, C.Group, "o grupo certo")
			if w.mute > 0 then
				w.mute -= 1
				error("503")
			end
			return answer("Tela")
		end
		w.services.GroupService = { PromptJoinAsync = function(_, id)
			t.eq(id, C.Group, "a janela do grupo certo")
			w.prompts += 1
			table.insert(w.later, { w.now + 0.5, coroutine.running() }) -- a pessoa pensa um pouco
			coroutine.yield()
			if w.click == "Error" then
				error("sem janela")
			elseif w.click ~= "Join" then
				return STATUS[w.click]
			end
			local before = w.member
			w.member, w.kept.Tela = true, nil
			return if before then STATUS.AlreadyMember else STATUS.Joined
		end }
		-- o servidor
		w.data = { Tutorial = x.step or DONE, Rated = x.rated or 2, Looks = { Cookies = 0, Own = {}, On = "" }, Club = x.club or { Paid = false, Asked = 0, Liked = 0 } }
		w.sys = Server.Make({
			Now = function() return w.now end, Wait = function(s) table.insert(w.later, { w.now + s, coroutine.running() }) coroutine.yield() end,
			Profile = function() return { Data = w.data, CanSave = w.closed ~= true, Final = false } end, PlayTime = function() return x.play or 5000 end,
			In = function() return if w.down then nil else answer("Servidor") end, Role = function() return if w.down then nil else answer("Cargo") end,
			Push = function() w.push() end, Log = function() end,
		})
		local CALLS = { Out = "Out", Member = "Member", Take = "Take", Seen = "Seen", Star = "Star" }
		w.answer = function(key, what, extra)
			t.eq(key, "Club", "só este remoto")
			table.insert(w.later, { w.now + 0.1, coroutine.running() }) -- a rede
			coroutine.yield()
			return w.sys[CALLS[what]](w.player, extra)
		end
		-- a tela em volta
		w.fakes.ZoneLight = setmetatable({}, { __index = function() return function() return nil end end })
		w.fakes.Juice = { Confetti = function() w.confetti += 1 end }
		w.fakes.Alarm = { IsActive = function() return w.alarm == true end }
		w.fakes.Hud = { Screen = function() return screenOf(w.view, touch) end }
		w.fakes.GiftScene = { Play = function() return false end }
		for _, name in { "PromptButtonHoldBegan", "PromptButtonHoldEnded" } do
			w.services.ProximityPromptService[name] = w.make("BindableEvent").Event
		end
		local body = w.make("Model")
		w.make("Humanoid", body).Health = 100
		w.player.Character = body
		w.player:SetAttribute("Tutorial", w.data.Tutorial)
		local gui = w.make("ScreenGui", w.gui)
		gui.Name = "AvenidaToasts"
		w.column = w.make("Frame", gui)
		w.column.Name = "Toasts"
		w.Club, w.Card, w.Panel, w.Rate, w.Turn = w.client("Club"), w.client("ClubCard"), w.client("GiftPanel"), w.client("RateCard"), w.client("ScreenTurn")
		w.Rate.Start(w.column)
		w.state = function(): any
			return { Tutorial = w.data.Tutorial, Club = w.sys.State(w.player), Looks = table.clone(w.data.Looks), Gifts = { Since = w.now - 300, Got = 0, Turn = w.now + 9e4, Income = 100, Count = 3 } }
		end
		w.push = function()
			local s = w.state()
			w.last = s
			w.Club.SetSnapshot(s)
			w.Panel.Update(s.Gifts, s.Looks)
		end
		w.Club.Start({ Host = w.column })
		w.push()
		w.run(2)
		w.open = function()
			local s = w.state()
			w.Panel.Open({ State = s.Gifts, Looks = s.Looks, Take = function() end, Gallery = function() end })
			w.run(0.5)
			return w.find("GiftPanel").Body:FindFirstChild("Club")
		end
		w.card = function(): any
			local home = w.gui:FindFirstChild(NAME)
			return home and home:FindFirstChildWhichIsA("Frame")
		end
		-- uma entrega: o servidor escolhe o cartão e a tela recebe o aviso
		w.deliver = function(amount: number): boolean
			return w.Card.Delivered({ amount = amount, club = w.sys.Ask(w.player, amount) })
		end
		w.sent = function(what: string): number
			local n = 0
			for _, one in w.calls do
				n += if one[1] == "Club" and one[2] == what then 1 else 0
			end
			return n
		end
		return w
	end
	local function clean(w: any, what: string)
		t.eq(#w.warns, 0, what .. ": " .. tostring(w.warns[1]))
	end
	local function said(w: any): string
		return if #w.toasts > 0 then w.toasts[#w.toasts].text else ""
	end
	local function words(button: any): string
		return button:FindFirstChildOfClass("TextLabel").Text
	end

	---------------------------------------------------------------- a tela olha primeiro; o servidor só pergunta quando ela avisa
	local w = new()
	t.check(w.asks.Tela == 1 and w.asks.Servidor == 0 and w.asks.Cargo == 0, "não é do grupo: só a tela perguntou")
	t.check(w.sent("Out") == 1 and w.sent("Member") == 0, "e contou ao servidor que não")
	t.eq(w.Club.Mine(), false)
	local strip = w.open()
	t.check(strip ~= nil and strip.Go.Visible and words(strip.Go) == "ENTRAR" and not strip.Stamp.Visible and not strip.Seal.Visible, "a faixa: ENTRAR")
	t.check(strip.Prize.Count.Text == "x3" and strip.Prize.Shops.Text == "+5% nas lojas", "com o que vem")
	-- entra pela janela do jogo, com a tela aberta
	w.press(strip.Go)
	w.press(strip.Go)
	w.run(0.2)
	t.eq(w.prompts, 1, "dois toques, uma janela")
	t.eq(w.asks.Servidor, 0, "com a janela aberta, o servidor ainda não perguntou nada")
	w.run(2)
	t.check(w.asks.Servidor == 1 and w.asks.Cargo == 0, "entrou: agora sim, uma pergunta, com a resposta nova")
	t.check(w.data.Looks.Cookies == 3 and w.data.Club.Paid == true, "três biscoitos no save")
	t.check(not strip.Go.Visible and strip.Stamp.Visible and strip.Seal.Visible and not strip.Prize.Visible, "a faixa: RECEBIDO, com o selo")
	t.check(said(w) == "Valeu por entrar! +3 biscoitos de ouro e +5% nas lojas." and w.toasts[#w.toasts].kind == "good" and w.confetti == 1, said(w))
	t.eq(#w.toasts, 1, "um aviso só")
	t.eq(w.sys.Times(w.player, "Rob"), 1.05, "e os 5% valem")
	clean(w, "entrou")

	---------------------------------------------------------------- fechou a janela, a conta não pode, pedido pendente, e a janela que não abre
	for click, want in { None = "", JoinRequestPending = Strings.pt.CLUB_ASKED, Error = Strings.pt.STORE_FAILED } do
		w = new({ click = click })
		strip = w.open()
		w.press(strip.Go)
		w.run(2)
		t.eq(said(w), want, click)
		t.check(w.asks.Servidor == 0 and w.sent("Take") == 0 and w.data.Looks.Cookies == 0, click .. ": o servidor nem é incomodado")
		t.check(strip.Go.Visible and words(strip.Go) == "ENTRAR", click .. ": o botão continua lá, quieto")
		w.press(strip.Go)
		w.run(1)
		t.eq(w.prompts, 2, click .. ": dá para tentar de novo")
		t.eq(#w.warns, if click == "Error" then 2 else 0, click)
	end

	---------------------------------------------------------------- já era do grupo: a tela avisa, o servidor confirma, e o presente espera um toque
	w = new({ member = true })
	t.check(w.asks.Servidor == 1 and w.sent("Member") == 1 and w.data.Looks.Cookies == 0, "confirmou, sem pagar sozinho")
	t.eq(w.shared("MenuRules").Waiting(w.last).Gifts, 1, "a bolinha")
	strip = w.open()
	t.eq(words(strip.Go), "PEGAR")
	w.press(strip.Go)
	w.run(1)
	t.check(w.prompts == 0 and w.data.Looks.Cookies == 3 and strip.Stamp.Visible, "pegou, sem janela nenhuma")
	t.eq(w.shared("MenuRules").Waiting(w.last).Gifts, nil, "a bolinha some")
	w.press(strip.Go)
	w.run(1)
	t.check(w.sent("Take") == 1 and w.data.Looks.Cookies == 3, "o que já foi não pede de novo")
	clean(w, "já era")
	-- já recebeu noutra visita: a faixa quieta desde o começo
	w = new({ member = true, club = { Paid = true, Asked = 0, Liked = 0 } })
	strip = w.open()
	t.check(strip.Stamp.Visible and not strip.Go.Visible, "RECEBIDO")
	-- saiu do grupo depois de ganhar: pode voltar pelos 5%, e a faixa não promete os biscoitos de novo
	w = new({ club = { Paid = true, Asked = 0, Liked = 0 } })
	strip = w.open()
	t.check(words(strip.Go) == "ENTRAR" and not strip.Prize.Count.Visible and not strip.Prize.Cookie.Visible and strip.Prize.Shops.Visible, "só os 5%")
	w.press(strip.Go)
	w.run(2)
	t.check(w.data.Looks.Cookies == 0 and said(w) == "Que bom ter você de volta! +5% nas lojas." and strip.Stamp.Visible, said(w))

	---------------------------------------------------------------- o servidor não confirma: o aviso calmo, e o presente continua na faixa
	w = new()
	w.kept.Servidor, w.kept.Cargo = false, false -- o "não" velho nas duas guardas dele
	strip = w.open()
	w.press(strip.Go)
	w.run(2)
	t.check(said(w) == "Tudo certo! O presente chega na próxima visita." and w.toasts[#w.toasts].kind == "info", said(w))
	t.check(words(strip.Go) == "PEGAR" and w.data.Looks.Cookies == 0, "e ele fica lá")
	-- o Roblox mudo no servidor: tenta de novo e desiste sem travar a tela
	w = new()
	w.down = true
	strip = w.open()
	w.press(strip.Go)
	w.run(C.Retry * C.Tries + 2)
	t.eq(said(w), Strings.pt.CLUB_LATER)
	w.down = false
	w.run(C.Again)
	w.press(strip.Go)
	w.run(2)
	t.eq(w.data.Looks.Cookies, 3, "voltou: pegou")
	-- o Roblox mudo na tela: enquanto isso nenhum convite, e ela pergunta de novo depois
	w = new({ mute = 1 })
	t.check(w.Club.Mine() == nil and w.sent("Out") == 0 and w.sent("Member") == 0, "sem resposta: não conta nada ao servidor")
	t.eq(w.deliver(100), true, "o de curtir pode vir")
	w.run(2)
	t.eq(w.card().Name, "Like", "mas não o convite")
	w.run(30)
	t.check(w.Club.Mine() == false and w.sent("Out") == 1, "respondeu: agora sabe")

	---------------------------------------------------------------- na lição, ou desligado: sem faixa
	w = new({ step = 2 })
	t.eq(w.Club.View(), nil, "na lição")
	t.eq(w.open(), nil, "a janela sai como era")
	C.On = false
	w = Telas(t.readFile, { lang = "pt" })
	local off = w.shared("Config").Club
	off.On = false
	w.fakes.Juice = { Confetti = function() end }
	local quiet = w.client("Club")
	quiet.Start({ Host = w.make("Frame") })
	quiet.SetSnapshot({ Tutorial = DONE })
	w.run(3)
	t.check(quiet.View() == nil and #w.calls == 0 and #w.warns == 0, "desligado: nem pergunta")
	C.On = true

	---------------------------------------------------------------- o convite: na segunda entrega boa, com a tela livre, uma vez por visita
	w = new()
	t.eq(w.deliver(100), false, "a primeira ainda não")
	w.run(3)
	t.eq(w.card(), nil)
	t.eq(w.deliver(200), true, "a segunda: a vez é dele, e a oferta da loja espera")
	t.eq(w.card(), nil, "espera a tela ficar livre um instante")
	w.run(2)
	local card = w.card()
	t.check(card ~= nil and card.Name == "Club", "apareceu")
	t.eq(w.data.Club.Asked, 1, "o servidor contou")
	t.check(card:FindFirstChild("Title", true).Text == Strings.pt.CLUB_ASK and words(card:FindFirstChild("Go", true)) == "ENTRAR", "o que está escrito")
	t.eq(w.asks.Servidor, 0, "sem o servidor perguntar nada")
	t.check(not w.Rate.Free("AvenidaRate") and not w.Rate.Free("AvenidaAmanha") and w.Rate.Free(NAME), "os outros cartõezinhos esperam por ele")
	w.press(card:FindFirstChild("Go", true))
	w.run(0.2)
	t.check(w.card() == nil and w.prompts == 1, "ENTRAR: ele sai e a janela do Roblox abre")
	w.run(2)
	t.check(w.data.Looks.Cookies == 3 and said(w) == "Valeu por entrar! +3 biscoitos de ouro e +5% nas lojas.", "e o prêmio cai")
	for _ = 1, 2 do
		w.run(70)
		t.eq(w.deliver(1e5), false, "logo depois, mais nenhum")
	end
	-- o de favoritar (dono, 29/12), na mesma visita, longe do convite: FAVORITAR abre a janela do Roblox, e quem disse sim não vê outra vez
	do
		local done, asked = w.make("BindableEvent"), {}
		w.services.AvatarEditorService = { PromptSetFavoriteCompleted = done.Event, PromptSetFavorite = function(_, id, kind, on) table.insert(asked, { id, kind, on }) end }
		w.run(70)
		w.deliver(1e5)
		w.run(3)
		local fav = w.card()
		t.check(fav ~= nil and fav.Name == "Fav" and fav:FindFirstChild("Title", true).Text == Strings.pt.FAV_ASK and fav:FindFirstChild("Say", true).Text == Strings.pt.FAV_SAY, "favoritar: na tela")
		t.eq(w.data.Club.Faved, 1, "favoritar: contou")
		local cookies = w.data.Looks.Cookies
		w.press(fav:FindFirstChild("Go", true))
		w.run(0.5)
		t.check(w.card() == nil and #asked == 1 and asked[1][2] == roblox.Enum.AvatarItemType.Asset and asked[1][3] == true, "FAVORITAR: ele sai e a janela do Roblox abre")
		t.eq(w.data.Club.Star, false, "ainda não disse sim")
		done:Fire(roblox.Enum.AvatarPromptResult.Success)
		w.run(1)
		t.check(w.data.Club.Star == true and w.data.Looks.Cookies == cookies, "disse sim: fica guardado, sem prêmio nenhum")
		for _ = 1, 4 do
			w.run(100)
			t.eq(w.deliver(1e5), false, "e nesta visita, mais nenhum")
		end
	end
	clean(w, "o convite")

	---------------------------------------------------------------- os jeitos de fechar: o X, um toque fora, sozinho; e o que o tira da frente
	local function shown(kind: string, x: any?): any
		local q = new(x or (if kind == "Like" then { member = true } else nil))
		if kind == "Club" then
			q.deliver(100)
		end
		q.deliver(200)
		q.run(2)
		t.check(q.card() ~= nil and q.card().Name == kind, kind .. ": na tela")
		return q
	end
	for _, kind in { "Club", "Like" } do
		local q = shown(kind)
		q.press(q.card():FindFirstChild("Cross", true))
		q.run(0.3)
		t.check(q.card() == nil and q.prompts == 0, kind .. ": o X fecha, e só")
		q = shown(kind)
		q.services.UserInputService.TouchTapInWorld:Fire(roblox.Vector2.new(400, 200), false)
		q.run(0.3)
		t.check(q.card() ~= nil, kind .. ": o dedo que já estava ali não fecha")
		q.run(U.Read)
		q.services.UserInputService.TouchTapInWorld:Fire(roblox.Vector2.new(400, 200), true)
		q.services.UserInputService.InputBegan:Fire({ UserInputType = roblox.Enum.UserInputType.MouseButton1 }, true)
		q.services.UserInputService.InputBegan:Fire({ UserInputType = roblox.Enum.UserInputType.Keyboard }, false)
		q.run(0.1)
		t.check(q.card() ~= nil, kind .. ": um botão da tela ou uma tecla não é toque fora")
		q.services.UserInputService.TouchTapInWorld:Fire(roblox.Vector2.new(400, 200), false)
		q.run(0.3)
		t.eq(q.card(), nil, kind .. ": um toque fora fecha")
		q = shown(kind)
		q.run(U.Stay)
		t.check(q.card() == nil and #q.toasts == 0, kind .. ": ninguém tocou: some sozinho")
		q = shown(kind)
		q.player:SetAttribute("Chased", true)
		q.run(0.5)
		t.eq(q.card(), nil, kind .. ": começou a perseguição: sai da frente")
		q = shown(kind)
		q.open()
		q.run(0.3)
		t.eq(q.card(), nil, kind .. ": abriu uma janela: sai da frente")
		clean(q, kind)
	end

	---------------------------------------------------------------- o de curtir: igual para todo mundo, sem prêmio
	for _, x in { { member = true }, { club = { Paid = false, Asked = 3, Liked = 0 } } } do
		w = shown("Like", x)
		card = w.card()
		t.eq(card:FindFirstChild("Title", true).Text .. " " .. card:FindFirstChild("Say", true).Text, "CURTIU? DEIXA O SEU LIKE NA PÁGINA DO JOGO!")
		t.check(words(card:FindFirstChild("Go", true)) == "BELEZA!" and card:FindFirstChild("Cookie", true) == nil and card:FindFirstChild("Shops", true) == nil, "a mãozinha, a frase e o botão: nada de prêmio")
		t.eq(w.data.Club.Liked, 1, "contou")
		local before = #w.calls
		w.press(card:FindFirstChild("Go", true))
		w.run(1)
		t.check(w.card() == nil and #w.calls == before and w.prompts == 0 and #w.toasts == 0 and w.data.Looks.Cookies == 0, "BELEZA!: fecha, e mais nada")
	end

	---------------------------------------------------------------- a tela ocupada: espera; não deu: fica para outra entrega, sem gastar uma das vezes
	w = new()
	w.deliver(100)
	w.alarm = true
	t.eq(w.deliver(200), true)
	w.run(U.Wait + 2)
	t.check(w.card() == nil and w.data.Club.Asked == 0, "não apareceu, não contou")
	w.alarm = false
	t.eq(w.deliver(300), true, "a próxima entrega boa tenta de novo")
	w.run(2)
	t.check(w.card() ~= nil and w.data.Club.Asked == 1, "e aparece")
	-- entrou no grupo (pela faixa) enquanto o convite esperava: ele desiste
	w = new()
	w.deliver(100)
	w.alarm = true
	w.deliver(200)
	w.run(0.5)
	w.Club.Press()
	w.run(2)
	w.alarm = false
	w.run(3)
	t.check(w.data.Club.Paid == true and w.card() == nil and w.data.Club.Asked == 0, "já é do grupo: nada de convite")
	-- acabou de sair outro cartãozinho: o respiro
	w = new()
	w.deliver(100)
	w.Turn.Left("AvenidaRate")
	t.eq(w.deliver(200), false, "a nota rápida acabou de sair")
	w.run(Config.Tomorrow.Note.Apart + 1)
	t.eq(w.deliver(300), true, "passou o respiro")

	---------------------------------------------------------------- os outros esperam por ele, e ele por eles
	do
		local function has(path: string, text: string)
			t.check(string.find(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/" .. path), text, 1, true) ~= nil, path .. ": " .. text)
		end
		has("StoreOffer.luau", NAME)
		has("RateCard.luau", NAME)
		has("Hud.luau", NAME)
		has("ClientMain.client.luau", "not RateCard.Delivered(data) and not Club.Delivered(data) and not Tomorrow.Note()")
		has("ClientMain.client.luau", "Club.Start({ Host = toastHost })")
	end

	---------------------------------------------------------------- o lugar: em toda tela, inteiro, pequeno e fora do meio, dos dedos e dos botões
	for _, lang in { "pt", "en" } do
		for _, size in { { 812, 375 }, { 667, 375 }, { 640, 360 }, { 844, 390 }, { 932, 430 }, { 390, 844 }, { 360, 740 }, { 1024, 768 }, { 1280, 720 }, { 1920, 1080 } } do
			w = new({ lang = lang, size = size })
			for _, kind in { "Club", "Like" } do
				w.Card.Show(kind)
				w.run(0.1)
				local s = screenOf(w.view, size[1] < 1100)
				local at = HudLayout.Of(s)
				local one, name = w.card(), `{lang} {kind} em {size[1]} x {size[2]}`
				local box = { X = one.Position.X.Offset, Y = one.Position.Y.Offset, W = one.Size.X.Offset * s.Scale, H = one.Size.Y.Offset * s.Scale }
				t.check(box.X >= 0 and box.Y >= 0 and box.X + box.W <= size[1] and box.Y + box.H <= size[2], name .. ": inteiro")
				t.check(box.W * box.H <= size[1] * size[2] * 0.12, `{name}: pequeno ({math.floor(100 * box.W * box.H / size[1] / size[2])}% da tela)`)
				if size[1] > size[2] then
					t.check(box.X + box.W <= size[1] / 2 or box.X >= size[1] * 0.55, name .. ": o meio fica livre")
					for what, place in { menu = at.Menu, dinheiro = at.Stats, armas = at.Dock } do
						t.check(not HudLayout.Hit(box, place), name .. ": em cima de " .. what)
					end
					if s.Touch then
						t.check(not HudLayout.Hit(box, HudLayout.Attack(s)) and not HudLayout.Hit(box, HudLayout.Thumbs(s)), name .. ": em cima dos dedos")
					end
				end
				w.Card.Close()
				w.run(0.3)
			end
			clean(w, lang)
		end
	end
	-- virou o celular: vai para o lugar novo
	w = shown("Club")
	local was = w.card().Position
	w.view = roblox.Vector2.new(390, 844)
	w.run(0.6)
	t.check(w.card() ~= nil and w.card().Position ~= was, "virou o celular: ele acompanha")

	---------------------------------------------------------------- a faixa nunca espreme os cartões dos presentes
	for _, size in { { 1280, 720 }, { 844, 390 }, { 750, 381 }, { 390, 844 } } do
		w = new({ size = size })
		strip = w.open()
		local low = strip.Position.Y.Offset
		for n = 1, #Config.Gifts.List do
			local cell = w.find("Gift" .. n)
			t.check(cell.Size.Y.Offset >= 120 and cell.Position.Y.Offset + cell.Size.Y.Offset <= low, `{size[1]}: o presente {n} com {cell.Size.Y.Offset} de altura`)
		end
		local foot = w.find("Foot")
		t.check(low + strip.Size.Y.Offset <= foot.Parent.AbsoluteSize.Y - foot.Size.Y.Offset, size[1] .. ": e a faixa em cima do pé")
		w.Panel.Close()
	end

	---------------------------------------------------------------- com os movimentos ligados: entra, dá o pulinho e sai inteiro
	w = shown("Club", { motion = true })
	w.run(1)
	w.press(w.card():FindFirstChild("Cross", true))
	w.run(1)
	t.eq(w.gui:FindFirstChild(NAME), nil, "nada fica para trás")
	clean(w, "com movimento")
end
