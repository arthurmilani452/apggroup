--[[
	O CHAMAR AMIGO na tela (StarterPlayerScripts/FriendSeat, FriendPanel e Hud de verdade, em tools/preview/telas): quando existe o ladrilho AMIGOS do MENU e
	o que a plaquinha dele diz, a chegada de um amigo (a foto voa para dentro do MENU), a telinha do convite, o prêmio do amigo novo e o a mais no cartão da
	entrega. O desenho em si é conferido por foto.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local DONE = Config.Tutorial.Steps + 1
	local NAMES = { [11] = "Bia", [12] = "Leo", [13] = "Duda", [14] = "Nina" }

	-- can = o que o Roblox responde a "ele pode convidar?" (nil = dá erro)
	local function new(lang: string?, motion: boolean?, can: boolean?): any
		local w = Telas(t.readFile, { lang = lang or "pt", pictures = { "amigo_mais", "biscoito_ouro" }, motion = motion })
		w.can, w.invites, w.notices, w.confetti, w.gallery = can, {}, {}, 0, 0
		w.services.UserInputService.TouchEnabled = false -- num computador
		w.player:SetAttribute("LessMotion", not motion)
		w.fakes.ZoneLight = setmetatable({}, { __index = function() return function() return nil end end })
		w.fakes.ScreenTurn = { Free = function() return w.busy ~= true end }
		w.fakes.Juice = { Confetti = function() w.confetti += 1 end }
		w.fakes.ShineFX = { Band = function() end }
		w.fakes.MissionBoard = { Notice = function(_, order, opts)
			opts.order = order
			table.insert(w.notices, opts)
		end }
		w.services.SocialService = {
			CanSendGameInviteAsync = function() return if w.can == nil then error("o Roblox não respondeu") else w.can end,
			PromptGameInvite = function(_, who, options) table.insert(w.invites, { who = who, text = options.PromptMessage }) end,
		}
		w.services.Players.GetPlayerByUserId = function(_, id) return if NAMES[id] then { DisplayName = NAMES[id] } else nil end
		local gui = w.make("ScreenGui", w.panels.Parent)
		gui.AbsoluteSize = w.view
		w.gui, w.Hud, w.Seat, w.Panel = gui, w.client("Hud"), w.client("FriendSeat"), w.client("FriendPanel")
		w.Hud.Mount(gui)
		w.host = w.make("Frame", gui)
		local order = 0
		w.start = function(state: any)
			w.Seat.Start({ Host = w.host, State = state, Order = function()
				order += 1
				return order
			end, Gallery = function() w.gallery += 1 end, Tag = function(text) w.tag = text end })
			w.run(0.5)
		end
		return w
	end
	local function snap(ids: { number }?, step: number?): any
		return { Wallet = 12500, Tutorial = step or DONE, Friends = { Ids = ids or {} } }
	end
	local function tile(w: any): boolean -- o ladrilho AMIGOS aparece no MENU?
		return w.Hud.On.Friends ~= nil
	end
	local function clean(w: any, what: string)
		t.eq(#w.warns, 0, what .. ": " .. tostring(w.warns[1]))
	end
	local function last(w: any): string
		return if #w.toasts > 0 then w.toasts[#w.toasts].text else ""
	end

	---------------------------------------------------------------- na lição não há nada; depois dela, quem está só tem o ladrilho, sem plaquinha
	local w = new("pt", false, true)
	w.start(snap({ 11 }, 3))
	t.check(not tile(w) and w.tag == nil, "na lição, nada")
	t.check(w.find("Friend", w.gui) == nil, "e nada solto na tela")
	w.Seat.Update(snap({}))
	w.run(0.5)
	t.check(tile(w), "acabou a lição: o ladrilho")
	t.eq(w.tag, nil, "sozinho, sem plaquinha")

	---------------------------------------------------------------- chegou um amigo: a plaquinha diz na hora o que já vale; o aviso, um de cada vez e só com a tela livre
	w.busy = true
	w.Seat.Update(snap({ 11, 12 }))
	w.run(1)
	t.check(w.tag == "+20%" and #w.toasts == 0, "com a tela ocupada o aviso espera")
	w.busy = false
	for _ = 1, 12 do -- (o segundo só entra na volta seguinte do relógio)
		if #w.toasts == 0 then
			w.step(1 / 30)
		end
	end
	t.eq(#w.toasts, 1, "o primeiro")
	w.run(1)
	t.check(#w.toasts == 2 and w.toasts[1].text == "Bia chegou! +10% nas lojas para os dois." and w.toasts[2].text == "Leo chegou! +10% nas lojas para os dois.", "um aviso para cada")
	w.Seat.Update(snap({ 11, 12, 13, 14 }))
	w.run(2)
	t.eq(w.tag, "+30%", "nunca passa de três")
	t.check(#w.toasts == 4 and last(w) == "Nina chegou!", "o quarto chega, mas não soma")
	w.Seat.Update(snap({ 12 }))
	w.run(0.3)
	t.eq(w.tag, "+10%", "foram embora")
	w.Seat.Update(snap({}))
	w.run(0.3)
	t.check(w.tag == nil and tile(w), "sozinho de novo")

	---------------------------------------------------------------- a barra da esteira não muda nada: o ladrilho mora no MENU
	w.Hud.Dock("Treadmill", roblox.Vector2.new(Config.FX.Treadmill.Bar.W, Config.FX.Treadmill.Bar.H))
	w.Seat.Update(snap({ 11 }))
	w.run(1)
	t.check(tile(w) and w.tag == "+10%", "na esteira também, com o amigo que chegou")
	w.Hud.Dock("Treadmill", nil)

	---------------------------------------------------------------- a telinha: a pessoa e três lugares; tocar na vaga ou no botão chama
	w.Hud.On.Friends()
	w.run(0.6)
	local page = w.find("Page")
	t.eq(page.Name0.Text, "VOCÊ")
	t.eq(page.Name1.Text, "Bia")
	t.eq(page.Name2.Text, "CHAMAR")
	t.check(page:FindFirstChild("Call1") == nil and page:FindFirstChild("Call2") ~= nil and page:FindFirstChild("Call3") ~= nil, "só a vaga chama")
	t.check(string.find(w.find("Rule").Text, "+10%", 1, true) ~= nil and string.find(w.find("New").Text, tostring(Config.Friends.Cookies), 1, true) ~= nil, "a regra com os números de verdade")
	w.press(w.find("Primary"))
	w.run(0.6)
	t.eq(#w.invites, 1, "a janela do Roblox")
	t.check(w.invites[1].who == w.player and #w.invites[1].text > 0 and #w.invites[1].text <= 50, "o recado do convite é curto: " .. w.invites[1].text)
	w.press(page.Call2)
	w.run(0.6)
	t.eq(#w.invites, 2, "a vaga também")
	w.Seat.Update(snap({ 11, 13 }))
	w.run(1)
	t.eq(w.find("Page").Name2.Text, "Duda", "chegou com ela aberta: aparece")
	w.can = false
	w.press(w.find("Primary"))
	w.run(0.6)
	local CANT = w.shared("Locale").T("FRIEND_CANT")
	t.check(#w.invites == 2 and last(w) == CANT, "a conta que não pode: só o aviso")
	w.toasts, w.can = {}, nil
	w.run(3)
	w.press(w.find("Primary"))
	w.run(0.6)
	t.check(#w.invites == 2 and last(w) == CANT, "o Roblox não respondeu: a mesma coisa")
	clean(w, "a primeira tela")

	---------------------------------------------------------------- o State chega a toda hora: só o que muda na telinha a refaz
	local button = w.find("Primary")
	local rich = snap({ 11, 13 })
	rich.Wallet = 99999
	w.Seat.Update(rich)
	w.run(0.2)
	t.check(w.find("Primary") == button and button.Parent ~= nil, "só o dinheiro mudou: o mesmo botão, debaixo do dedo")
	NAMES[13] = "Duda 2"
	w.Seat.Update(rich)
	w.run(0.2)
	t.check(w.find("Primary") ~= button and w.find("Page").Name2.Text == "Duda 2", "o nome mudou: outra")
	NAMES[13] = "Duda"
	clean(w, "o State com ela aberta")

	---------------------------------------------------------------- o prêmio do amigo novo espera a tela livre, diz de quem é e leva aos visuais do cachorro
	w.busy = true
	for _, news in { { cookies = 2, name = "Bia", host = true }, { cookies = 2, name = "Leo", host = false }, { cookies = 2, name = "", host = false } } do
		w.Seat.Gift(news)
	end
	w.Seat.Gift(nil)
	w.run(1)
	t.eq(#w.notices, 0, "a tela ocupada")
	w.busy = false
	w.run(1.5)
	t.eq(#w.notices, 3, "os três, um depois do outro")
	t.check(w.notices[1].Text == "Bia terminou a lição." and w.notices[2].Text == "Leo chamou você." and w.notices[3].Text == "Você veio por um convite.", "cada um com o seu texto")
	t.check(w.notices[1].Icon == "amigo_mais" and #w.notices[1].Items == 1 and w.confetti == 3, "a figurinha, os biscoitos e a festa")
	w.notices[1].Press()
	t.eq(w.gallery, 1, "e tocar leva aos visuais")
	clean(w, "o prêmio")

	---------------------------------------------------------------- o celular demorou para abrir: o prêmio que chegou antes do lugar existir não se perde
	w = new("pt", false, true)
	w.Seat.Gift({ cookies = 2, name = "Leo", host = false })
	w.run(3)
	t.eq(#w.notices, 0, "ainda carregando")
	w.start(snap({}))
	w.run(1)
	t.check(#w.notices == 1 and w.notices[1].Text == "Leo chamou você.", "abriu: o aviso")
	clean(w, "o prêmio que chegou cedo")

	---------------------------------------------------------------- a conta que não pode convidar: sozinha, não vê nada; com um amigo, vê
	w = new("en", false, false)
	w.start(snap({}))
	t.check(not tile(w), "sem poder convidar, sozinha: nada")
	w.Seat.Update(snap({ 12 }))
	w.run(1)
	t.check(tile(w) and w.tag == "+10%", "com um amigo, o bônus dela aparece")
	clean(w, "a que não pode")

	---------------------------------------------------------------- com os movimentos: a foto voa para dentro do MENU e some; quem sai no meio do voo não fica
	w = new("en", true, true)
	w.start(snap({}))
	local menu = w.find("Menu", w.gui)
	menu.AbsoluteSize, menu.AbsolutePosition = roblox.Vector2.new(54, 54), roblox.Vector2.new(10, 560)
	w.Seat.Update(snap({ 11 }))
	w.run(0.4)
	local photo = w.find("FriendHello", w.gui)
	t.check(photo ~= nil and #w.toasts == 0 and string.find(w.find("Photo", photo).Face.Photo.Image, "id=11&") ~= nil, "voando, com a foto dele")
	for _ = 1, 60 do -- até o último quadro do voo
		if photo.Parent then
			w.at = photo.Position.X.Offset
			w.step(1 / 30)
		end
	end
	t.check(w.find("FriendHello", w.gui) == nil and #w.toasts == 1 and math.abs(w.at - 37) < 30, "e some dentro do botão do MENU (" .. w.at .. ")")
	w.Seat.Update(snap({ 11, 12 }))
	w.run(0.4)
	t.check(w.find("FriendHello", w.gui) ~= nil, "o outro voando")
	w.Seat.Update(snap({ 11 }))
	w.run(1.2)
	t.check(w.find("FriendHello", w.gui) == nil and w.tag == "+10%" and #w.toasts == 1, "saiu no meio: nem aviso, nem foto")
	clean(w, "com os movimentos")

	---------------------------------------------------------------- o cartão da entrega conta de onde veio o a mais
	w = new("pt", false, true)
	local Card = w.client("DeliveryCard")
	local function card(data: any): any
		data.drops = { Decoders = {}, Pistons = {}, Parts = 0, Blueprints = {} }
		coroutine.wrap(function()
			Card.Show(w.host, 1, data, tostring)
		end)()
		w.run(1.2)
		return w.find("Delivery", w.host)
	end
	local one = card({ amount = 72, friends = { 11, 12 } })
	t.eq(w.find("Bonus", one).Text, "+20%")
	t.check(string.find(w.find("Friend", one).Face.Photo.Image, "id=12&") ~= nil, "com a foto do último que chegou")
	t.check(w.find("Amount", one).Position.X.Offset + w.find("Amount", one).Size.X.Offset <= w.find("Friend", one).Position.X.Offset - w.find("Friend", one).Size.X.Offset / 2 + 1, "o dinheiro não passa por baixo dela")
	one = card({ amount = 60, friends = {} })
	t.check(w.find("Bonus", one) == nil and w.find("Friend", one) == nil, "sozinho: o cartão de sempre")
	one = card({ amount = 60 })
	t.check(w.find("Bonus", one) == nil, "na invasão também")
	-- o saco tomado de um ladrão rival: o nome dele não passa por baixo da cara
	local usual = card({ amount = 60, item = "Anel", rarity = "Raro" })
	local wide = w.find("Item", usual).Size.X.Offset
	one = card({ amount = 60, rival = Config.Rivals.People[1].Id })
	t.eq(w.find("Item", one).Size.X.Offset, wide - Config.UI.Delivery.Face / 2, "a cara dele tem o seu lugar")
	-- a arma rara saiu e a de base ainda não é dela: uma linha a mais diz o que comprar
	local plain = card({ amount = 60, arm = { Id = "Picole", Won = true, Have = 3, Need = 15 } })
	t.check(w.find("Buy", plain) == nil and w.find("Arm", plain) ~= nil, "já tem o taco: só o nome")
	local short = card({ amount = 60, arm = { Id = "Picole", Won = true, Have = 3, Need = 15, Buy = "TacoMadeira" } })
	t.eq(w.find("Buy", short).Text, "Para usar, compre no Ferro-Velho: Taco de Madeira")
	t.eq(short.Size.Y.Offset, plain.Size.Y.Offset + Config.UI.Delivery.ArmBuyH, "o cartão cresce o que ela pede")
	t.check(w.find("Buy", short).Position.Y.Offset + w.find("Buy", short).Size.Y.Offset <= w.find("Arm", short).Size.Y.Offset, "dentro da tábua")
	clean(w, "o cartão")
end
