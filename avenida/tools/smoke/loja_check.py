#!/usr/bin/env python3
"""
Confere a loja de Robux num servidor do Roblox de verdade: a vitrine de hoje (só o que existe) e a cheia, o boneco da pessoa nos quadros, a
prova, a roda de danças, a oferta na hora certa, o relógio do turbo e da festa no canto da tela, e o cartaz da festa.

    python3 avenida/tools/smoke/loja_check.py                 # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/loja_check.py --dump <a.json> # também grava a árvore das telas, para desenhar o estudo de composição

Os módulos são os de avenida/src, com um boneco R15 criado pelo Roblox. Os IDs são os de verdade, do Config; a primeira parte apaga, SÓ aqui
dentro, os dos itens novos, para conferir que o que não existe no Roblox não aparece; e a parte do 4x, das malas de dinheiro e dos presentes põe
números de mentira nos que o dono ainda não criou. Nenhuma compra é feita. Não exercitado: o dedo num botão, o som, o desenho numa tela de verdade e o convite de compra do Roblox.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

MODULES = ("UISound", "Skin", "UIKit", "Toy", "Juice", "PanelKit", "JunkShop", "DeliveryCard", "HaulTag", "PrizeWords", "FriendPanel", "BodyAnim", "FX", "StoreFX", "Doll", "StorePanel", "StoreGive", "StoreGift", "StoreOffer", "DanceWheel",
           "Hud", "PartyFX")


def store_ids():
    """Os números das vendas como estão no Config (na sessão, o screens_check põe números de mentira no VIP, no SKATE e na FESTA)."""
    text = open(os.path.join(game_check.SHARED, "Config.luau"), encoding="utf-8").read()
    block = text[text.index("\nConfig.Store = {"):]
    return [int(n) for n in re.findall(r'Kind = "(?:Pass|Product)"[^\n]*?\bId = (\d+)', block[:block.index("\n}")])]


def gift_ids():
    """Os números dos produtos de dar de presente (o laço logo depois do Config.Store)."""
    text = open(os.path.join(game_check.SHARED, "Config.luau"), encoding="utf-8").read()
    block = text[text.index("-- DAR DE PRESENTE"):text.index('Config.Store.Items["Gift_" .. key]')]
    return [int(n) for n in re.findall(r"\b\w+ = (\d+)", block)]


def build_script():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry")]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list([(n, game_check.slim(t)) for n, t in screens_check.shared_sources()]),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, game_check.slim(screens_check.client_source(n))) for n in screens_check.with_needs(MODULES)]),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in screens_check.icons_without_id()) + " }",
        "local WEAPONS = {" + ", ".join(f'"{w}"' for w in screens_check.WEAPONS) + "}",
        museum_check.HEAD, screens_check.PRELUDE, BODY,
    ])


BODY = r"""
local ok, err = pcall(function()
	local Store = Config.Store
	Locale.Set("pt")
	---------------------------------------------------------------------
	-- um boneco de verdade no lugar do de mentira, e os quadros que só a tela tem
	---------------------------------------------------------------------
	local floor = Instance.new("Part")
	floor.Size, floor.Anchored, floor.CFrame, floor.Parent = Vector3.new(400, 1, 400), true, CFrame.new(0, 0.5, 0), map
	local me = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	me.Parent = map
	me.HumanoidRootPart.Anchored = true
	local HOME = CFrame.new(0, 1 + me.HumanoidRootPart.Size.Y / 2 + me.Humanoid.HipHeight, 0)
	me:PivotTo(HOME)
	player.Character = me
	player.CharacterAdded = signal()
	_G.Tela.Players.GetPlayers = function() return { player, player, player } end
	local pre, sim = signal(), signal()
	_G.Tela.RunService.PreRender, _G.Tela.RunService.PreSimulation = pre, sim
	local pump = game:GetService("RunService").Heartbeat:Connect(function(dt) sim:Fire(dt) pre:Fire(dt) end)
	local realBare = UIKit.bare
	UIKit.bare = function(props, text, fn) local b, t = realBare(props, text, fn) press[b] = fn return b, t end
	local Doll = require(Client.Doll)
	local newDoll = Doll.New
	r.dolls = 0
	Doll.New = function(area, look)
		local doll = newDoll(area, look)
		if doll then
			r.dolls += 1
			dolls[doll.View] = table.clone(look)
			local show = doll.Show
			doll.Show = function(other) dolls[doll.View] = table.clone(other) show(other) end
		end
		return doll
	end
	local StorePanel, StoreOffer, StoreFX, DanceWheel = require(Client.StorePanel), require(Client.StoreOffer), require(Client.StoreFX), require(Client.DanceWheel)
	StoreFX.Start()
	DanceWheel.Start(playerGui)
	task.spawn(StoreOffer.Start)
	task.wait()
	local offers, wheels = playerGui.AvenidaOffer, playerGui.AvenidaDance

	local function owned(own, over)
		local s = { Vip = own.Vip == true, Skate = own.Skate == true, Style = "Classico", Owed = 0, Own = own }
		for k, v in over or {} do s[k] = v end
		return s
	end
	local state = {}
	local function mine(own, over)
		state = snapshot({ Escape = { Smoke = 2, Banana = 0, Skate = own.Skate == true }, Store = owned(own, over) })
		StorePanel.Update(state)
		StoreOffer.Update(state)
	end
	local function body() local s = panels:FindFirstChild("StoreScrim") return s and s.Store.Body end
	local function face(button) return button:FindFirstChildOfClass("TextLabel").Text end
	local function number(text) return (string.gsub(text, "[^%d]", "")) end
	local function button(card) return card:FindFirstChild("Primary") or card:FindFirstChild("Action") end
	local function listed()
		local names = {}
		for _, page in require(Shared.StoreRules).Pages(Store) do
			for _, key in page.Items do if body().Cards:FindFirstChild(key) then table.insert(names, key) end end
		end
		return names
	end
	local function grab(name, tree) out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = round(dump(tree)) } end
	local function calm(on) player:SetAttribute("LessMotion", on) player:SetAttribute("LessMotionManual", true) end
	-- quantas peças o boneco do quadro tem e o quanto a mão dele andou em meio segundo
	local function alive(area)
		local d = area:FindFirstChild("Doll", true)
		if not d then return { 0, 0 } end
		local model, n = d:FindFirstChildOfClass("Model"), 0
		for _, p in d:GetDescendants() do if p:IsA("BasePart") then n += 1 end end
		local hand = model:FindFirstChild("RightHand")
		local from, far = hand.Position, 0
		for _ = 1, 12 do task.wait(0.05) far = math.max(far, (hand.Position - from).Magnitude) end
		return { n, math.floor(far * 100) / 100 }
	end
	calm(false)

	---------------------------------------------------------------------
	-- uma loja com só o VIP, o SKATE e a FESTA: o que não tem número do Roblox não aparece
	---------------------------------------------------------------------
	Store.Items.Private.On = false
	local real = {} -- os números, de volta na loja cheia
	for key, item in Store.Items do
		if item.Kind == "Pass" or item.Kind == "Product" then
			real[key] = item.Id
			if key ~= "Vip" and key ~= "Skate" and key ~= "Party" then item.Id = 0 end
		end
	end
	mine({})
	view = Vector2.new(1280, 720)
	StorePanel.Toggle() task.wait(0.8)
	r.today = listed()
	r.todayTabs = body():FindFirstChild("TabForte") ~= nil
	r.todayPrices = {}
	for _, key in r.today do table.insert(r.todayPrices, number(face(button(body().Cards[key])))) end
	r.todayTerm = { body().Cards.Vip.Term.Text, body().Cards.Party.Term.Text }
	for _, key in r.today do press[button(body().Cards[key])]() task.wait() end
	r.todayOrders = table.concat(orders, " ")
	local said = #toasts
	orderAnswer = function() return false, "STORE_OWNED" end
	press[button(body().Cards.Party)]()
	r.refused = #toasts - said
	orderAnswer = function() return true end
	table.clear(orders)
	r.vipDoll = alive(body().Cards.Vip)
	StorePanel.Toggle() settle()
	-- a roda de hoje: as duas de graça e, no meio, a do VIP com o preço
	DanceWheel.Open() task.wait(0.5)
	local function plates()
		local names = {}
		for _, b in wheels.Wheel.Ring:GetChildren() do if b:IsA("TextButton") then table.insert(names, b.Name .. (if b:FindFirstChild("Price") then "=" .. number(b.Price.Text.Text) else "")) end end
		table.sort(names)
		return table.concat(names, " ")
	end
	r.wheelToday = plates()
	press[wheels.Wheel.Ring.Ventilador]() task.wait()
	r.wheelAsk = orders[1]
	r.wheelShut = wheels:FindFirstChild("Wheel") == nil
	table.clear(orders)
	-- cada tela de hoje, nos tamanhos
	calm(true)
	local SIZES = { { "pc", 1280, 720, "pt" }, { "celular", 750, 381, "pt" }, { "celular_en", 750, 381, "en" }, { "empe", 390, 844, "pt" }, { "tablet", 1375, 1032, "pt" }, { "tv", 1920, 1080, "pt" } }
	for _, s in { SIZES[1], SIZES[2], SIZES[4] } do
		view = Vector2.new(s[2], s[3])
		StorePanel.Toggle() task.wait(0.1)
		grab(s[1] .. "_hoje", panels)
		StorePanel.Toggle() settle()
	end

	---------------------------------------------------------------------
	-- a loja de verdade, com tudo criado: três páginas
	---------------------------------------------------------------------
	for key, id in real do Store.Items[key].Id = id end
	_G.Tela.MarketplaceService.GetProductInfo = function(_, asked)
		for _, item in Store.Items do if item.Id == asked then return { PriceInRobux = item.Price } end end
		error("sem resposta")
	end
	calm(false)
	view = Vector2.new(1280, 720)
	StorePanel.Toggle() task.wait(0.8)
	r.full = { table.concat(listed(), " ") }
	r.kit = { number(body().Cards.Kit.Picture.Apart.Text.Text), number(face(button(body().Cards.Kit))) }
	r.kitDoll = alive(body().Cards.Kit)
	r.turboSays = body().Cards.Turbo.What.Text .. " / " .. body().Cards.Turbo.Term.Text
	press[body().TabDinheiro]() task.wait(0.8)
	table.insert(r.full, (table.concat(listed(), " ")))
	press[body().TabEstilo]() task.wait(0.8)
	table.insert(r.full, (table.concat(listed(), " ")))
	r.trailDoll = alive(body().Cards.Trails)
	-- as fantasias: tocar troca a roupa do boneco; PROVAR fecha a loja e veste a pessoa, só nesta tela, e sai sozinho
	press[button(body().Cards.Outfits)]() task.wait(0.2)
	local function clothes(model) local n = 0 for _, f in model:GetChildren() do if f:IsA("Folder") and string.match(f.Name, "^Fantasia") then n += #f:GetDescendants() end end return n end
	local function staged() return body().Stage:FindFirstChild("Doll", true):FindFirstChildOfClass("Model") end
	r.outfits = { body().Stage.PickName.Text, clothes(staged()) }
	press[body().Side.Caramelo]() task.wait(0.1)
	table.insert(r.outfits, body().Stage.PickName.Text)
	table.insert(r.outfits, clothes(staged()))
	r.outfitBuy = face(body().Side.Primary)
	press[body().Side.Primary]() task.wait()
	r.outfitOrder = table.concat(orders, " ") table.clear(orders)
	Store.Try = 1.5
	press[body().Side.Try]() task.wait(0.6)
	r.trying = { panels:FindFirstChild("StoreScrim") == nil, me:FindFirstChild("FantasiaProva") ~= nil, offers:FindFirstChild("Offer") ~= nil, if offers:FindFirstChild("Offer") then offers.Offer.Item.Text else "" }
	task.wait(1.4)
	r.tryGone = me:FindFirstChild("FantasiaProva") == nil
	task.wait(3.2)
	r.tryCard = offers:FindFirstChild("Offer") == nil
	-- a dança provada: o corpo mexe, com o objeto na mão, e para
	StoreOffer.Try("Sanfona") task.wait(0.5)
	local function bent() local sum = 0 for _, d in me:GetDescendants() do if d:IsA("Motor6D") or d:IsA("AnimationConstraint") then local _, a = d.Transform:ToAxisAngle() sum += math.deg(math.abs(a)) end end return math.floor(sum) end
	local function props(name) local f = Workspace:FindFirstChild(Config.FX.Folder) return f ~= nil and f:FindFirstChild(name) ~= nil end
	r.danceTry = { bent(), props("DancaSanfona") }
	task.wait(1.8)
	r.danceStop = { bent(), props("DancaSanfona") }
	StoreOffer.Close()
	-- o que é dele: vestir, dançar, tirar
	StorePanel.Open("Outfits") task.wait(0.3)
	mine({ Ninja = true, Pombo = true }) task.wait()
	press[body().Side.Ninja]()
	r.wear = { face(body().Side.Primary), body().Side.Try.Visible }
	press[body().Side.Primary]() task.wait()
	table.insert(r.wear, face(body().Side.Primary))
	table.insert(r.wear, table.concat(orders, " ")) table.clear(orders)
	settle()
	StorePanel.Open("Dances") task.wait(0.3)
	press[body().Side.Pombo]() press[body().Side.Primary]() task.wait() settle()
	r.dance = { orders[1], panels:FindFirstChild("StoreScrim") == nil } table.clear(orders)
	do local four = Store.Items.Money4.Id -- (com o 4x à venda a cartela do 2x comprado vira a dele: isso vem lá embaixo)
	Store.Items.Money4.Id = 0
	mine({ Money = true, Train = true, Vip = true }) StorePanel.Open("Money") task.wait(0.4)
	r.done = { face(button(body().Cards.Money)), body().Cards.Money.Term.Text }
	StorePanel.Toggle() settle()
	Store.Items.Money4.Id = four end
	-- os estilos do skate continuam como eram
	mine({ Skate = true }, { Skate = true, Style = "Neon" }) StorePanel.Open("Skate") task.wait(0.2)
	press[body().Side.Fogo]() press[body().Side.Primary]() task.wait()
	r.style = { orders[1], face(body().Side.Primary) } table.clear(orders)
	StorePanel.Toggle() settle()
	calm(false)
	for _ = 1, 10 do StorePanel.Toggle() task.wait(0.12) StorePanel.Toggle() task.wait(0.05) end
	settle()
	r.left, r.preLeft = #panels:GetChildren(), pre:Count()
	mine({})

	---------------------------------------------------------------------
	-- o 4x, as malas de dinheiro e dar de presente (o que o dono ainda não criou entra com número de mentira)
	---------------------------------------------------------------------
	do
		local fake = {}
		for key, item in Store.Items do
			if (item.Kind == "Pass" or item.Kind == "Product") and item.Id == 0 then
				table.insert(fake, item)
				item.Id = 9000 + #fake
			end
		end
		r.newOnes = #fake
		local before = _G.Tela.Store.InvokeServer
		local PEOPLE = { { Id = 156, Name = "PipocaDoida", Amount = 540000 }, { Id = 157, Name = "RexBananada", Why = "GIFT_HAS" }, { Id = 158, Name = "LolaTurbo99", Why = "GIFT_WAIT" } }
		_G.Tela.Store.InvokeServer = function(_, action, id, to)
			table.insert(orders, action .. (if id then " " .. id else "") .. (if to then " " .. to else ""))
			if action == "Who" then return true, nil, PEOPLE end
			return orderAnswer(action, id)
		end
		local CASH = { Cash = { Cash1 = 780000, Cash2 = 3510000, Cash3 = 9360000, Cash4 = 3.168e21 } }
		view = Vector2.new(1280, 720)
		mine({}, CASH) StorePanel.Open("Money") task.wait(0.8)
		r.pages = { body():FindFirstChild("TabForte") ~= nil, body():FindFirstChild("TabDinheiro") ~= nil, body():FindFirstChild("TabEstilo") ~= nil }
		r.two = { number(face(button(body().Cards.Money))), body().Cards.Party:FindFirstChild("Gift") == nil, body().Cards.Money:FindFirstChild("Gift") ~= nil }
		mine({ Money = true }, CASH) task.wait(0.2)
		local four = body().Cards.Money4
		r.four = { body().Cards:FindFirstChild("Money") == nil, number(face(button(four))), four.Picture.Step.Text1.Text, four.Picture.Step.Text2.Text, four.What.Text }
		press[button(four)]() task.wait()
		r.fourOrder = orders[#orders]
		mine({ Money = true, Money4 = true }, CASH) task.wait(0.2)
		r.fourMine = { face(button(body().Cards.Money4)), body().Cards.Money4.Term.Text }
		press[body().TabDinheiro]() task.wait(0.8)
		r.cash = {}
		for _, key in { "Cash1", "Cash2", "Cash3", "Cash4" } do local c = body().Cards[key] table.insert(r.cash, c.Term.Text .. " " .. number(face(button(c)))) end
		-- o presente: a lista, a pergunta e só então o pedido
		table.clear(orders)
		press[body().Cards.Cash2.Gift]() task.wait(0.5)
		local side = body().Side
		r.who = { orders[1], side.People.Person1.Who.Text, side.People.Person1.Say.Text, side.People.Person2.Say.Text, side.People.Person3.Say.Text }
		r.whoFace = side.People.Person1.Face.Photo.Image
		press[side.People.Person2]() task.wait(0.1)
		r.whoNo = body().Side:FindFirstChild("Ask") == nil and #orders == 1
		press[side.People.Person1]() task.wait(0.4)
		r.sure = { body().Side.Ask.Sure.Text .. " " .. body().Side.Ask.For.Text, body().Side.Ask.Gains.Text, face(body().Side.Primary), #orders }
		press[body().Side.Primary]() task.wait(0.4)
		r.gave = { orders[2], body():FindFirstChild("Cards") ~= nil }
		-- o guardado: a mesma página, sem preço
		mine({}, { Cash = CASH.Cash, Bag = { { Key = "Vip" } } }) task.wait(0.2)
		r.bag = { body().Bag.What.Text }
		press[body().Bag.Hand]() task.wait(0.4)
		press[body().Side.People.Person1]() task.wait(0.4)
		table.insert(r.bag, body().Side.Ask.For.Text)
		table.insert(r.bag, face(body().Side.Primary))
		press[body().Side.Primary]() task.wait(0.2)
		table.insert(r.bag, orders[#orders])
		StorePanel.Toggle() settle()
		-- quem recebe: a caixa abre no alto
		local top, column = Instance.new("ScreenGui"), Instance.new("Frame")
		top.Name, top.Parent, column.Name, column.Size, column.Parent = "PresenteProva", playerGui, "Toasts", UDim2.fromOffset(470, 10), top
		local StoreGift = require(Client.StoreGift)
		StoreGift.Start({ Host = column, Order = function() return 1 end })
		StoreGift.Show({ Id = 156, Name = "PipocaDoida", Key = "Cash3", Amount = 9360000 })
		task.wait(2.6)
		local got = column:FindFirstChild("StoreGift")
		r.got = if got then { got.From.Text, got.Item.Text, got.Gives.Text } else {}
		task.wait(5)
		r.gotGone = column:FindFirstChild("StoreGift") == nil
		-- as fotos
		calm(true)
		for _, s in { { "pc", 1280, 720, "pt" }, { "celular", 844, 390, "pt" }, { "celular_en", 844, 390, "en" }, { "empe", 390, 844, "pt" } } do
			view = Vector2.new(s[2], s[3]) Locale.Set(s[4])
			mine({ Money = true }, CASH)
			StorePanel.Open("Kit") task.wait(0.1) grab(s[1] .. "_novo_melhorias", panels)
			press[body().TabDinheiro]() task.wait(0.05) grab(s[1] .. "_novo_dinheiro", panels)
			press[body().Cards.Cash2.Gift]() task.wait(0.1) grab(s[1] .. "_novo_pessoas", panels)
			press[body().Side.People.Person1]() task.wait(0.05) grab(s[1] .. "_novo_pergunta", panels)
			StorePanel.Toggle() settle()
		end
		StoreGift.Show({ Id = 156, Name = "PipocaDoida", Key = "Money" }) task.wait(0.8) grab("pc_novo_recebe", top)
		Locale.Set("pt") calm(false)
		task.wait(5.5)
		top:Destroy()
		for _, item in fake do item.Id = 0 end
		_G.Tela.Store.InvokeServer = before
		table.clear(orders) mine({})
	end

	---------------------------------------------------------------------
	-- a roda cheia: as de graça tocam; as outras têm preço, e tocar é provar
	---------------------------------------------------------------------
	DanceWheel.Toggle() task.wait(0.6)
	r.wheel = plates()
	r.wheelDoll = alive(wheels.Wheel.Ring.Pombo)
	press[wheels.Wheel.Ring.Posto]() task.wait(0.4)
	r.wheelTry = offers:FindFirstChild("Offer") ~= nil and offers.Offer.Item.Text
	StoreOffer.Close()
	mine({ Vip = true }) DanceWheel.Toggle() task.wait(0.4)
	r.wheelVip = plates()
	press[wheels.Wheel.Ring.VipPose]() task.wait()
	r.wheelPose = orders[#orders] table.clear(orders)
	mine({})

	---------------------------------------------------------------------
	-- a oferta: só na calma, com respiro, e "não mostrar hoje"
	---------------------------------------------------------------------
	local O = Store.Offer
	O.First, O.Every, O.Home, O.Stay = 0, 3, 1, 30
	local function card() local c = offers:FindFirstChild("Offer") return c and c.Item.Text or false end
	local function wait_(seconds) -- espera o cartão aparecer; devolve o nome dele e quanto demorou
		local t = os.clock()
		while os.clock() - t < seconds do if card() then return { card(), math.floor((os.clock() - t) * 10) / 10 } end task.wait(0.1) end
		return { false, seconds }
	end
	player:SetAttribute("Tutorial", 3) task.wait(2.5)
	r.offerTutorial = card()
	player:SetAttribute("Tutorial", Config.Tutorial.Steps + 1)
	r.offerHome = wait_(5)
	local first = os.clock()
	if card() then
		r.offerWords = { offers.Offer.Say.Text, offers.Offer.What.Text, offers.Offer.Term.Text, number(face(offers.Offer.Buy)) }
		press[offers.Offer.Buy]() task.wait()
		r.offerEarly = orders[1] or "nada" -- o cartão acabou de chegar: quem já tocava ali não compra
		task.wait(0.8)
		press[offers.Offer.Buy]() task.wait()
		r.offerBuy = orders[1] table.clear(orders)
		press[offers.Offer.Close]() task.wait(0.4)
	end
	r.offerClosed = card()
	r.offerNext = wait_(6)
	r.offerNext[3] = math.floor((os.clock() - first) * 10) / 10 -- contado do primeiro cartão: a conferência também gasta tempo no meio
	player:SetAttribute("Chased", true) task.wait(1)
	r.offerChased = card()
	-- o bilhete do amanhã na tela, e o respiro depois que ele sai (aqui, 4 s em vez de um minuto): a oferta espera
	local note = Config.Tomorrow.Note
	local other = Instance.new("ScreenGui")
	other.Name, other.Parent, note.Apart = "AvenidaAmanha", playerGui, 4
	player:SetAttribute("Chased", nil)
	task.wait(4.5)
	r.offerApart = { card() }
	other:Destroy()
	require(Client.ScreenTurn).Left("AvenidaAmanha")
	task.wait(2)
	r.offerApart[2] = card()
	r.offerApart[3] = wait_(6)
	note.Apart = 0 -- daqui em diante só o respiro da própria oferta
	StoreOffer.Close()
	task.wait(0.5) -- ele sai deslizando
	me:PivotTo(HOME + Vector3.new(300, 0, 0)) -- longe da base: agora só a entrega chama
	O.Home = 1e6
	for _, amount in { 1000, 1000, 1000, 9000 } do StoreOffer.Delivered(amount) end
	r.offerSoon = wait_(3)
	r.offerDelivery = wait_(7)
	if card() then
		me:SetAttribute("Carrying", 5000) task.wait(1)
		r.offerCarry = card()
		me:SetAttribute("Carrying", 0)
	end
	-- a festa da página fechada, na coluna dos avisos: aberta, a oferta sai da frente; a da entrega espera a festa acabar
	local toasts, column, party = Instance.new("ScreenGui"), Instance.new("Frame"), Instance.new("TextButton")
	toasts.Name, column.Name, party.Name = "AvenidaToasts", "Toasts", "AlbumCall"
	column.Parent, toasts.Parent = toasts, playerGui
	StoreOffer.Show("Money") task.wait(0.6)
	r.offerParty = { card() }
	party.Parent = column task.wait(0.5)
	r.offerParty[2] = card()
	StoreOffer.Delivered(90000) task.wait(6.5) -- a da entrega vem 5 s depois
	r.offerParty[3] = card()
	party:Destroy()
	r.offerParty[4] = wait_(5)
	StoreOffer.Close() task.wait(0.4)
	toasts:Destroy()
	StoreOffer.Show("Vip") task.wait(0.5)
	press[offers.Offer.Hide]() task.wait(0.4)
	r.offerQuiet = { orders[1], card() } table.clear(orders)
	O.Home = 1 me:PivotTo(HOME)
	r.offerHushed = wait_(5)
	mine({}, { Quiet = true })

	---------------------------------------------------------------------
	-- as fotos, com "menos movimento" (tudo no lugar), em cada tela
	---------------------------------------------------------------------
	calm(true)
	r.offerFits = {}
	for _, s in SIZES do
		view = Vector2.new(s[2], s[3])
		Locale.Set(s[4])
		mine({}, { Quiet = true })
		StorePanel.Open("Kit") task.wait(0.1)
		grab(s[1] .. "_ganhar", panels)
		press[body().TabEstilo]() task.wait(0.05)
		grab(s[1] .. "_estilo", panels)
		if s[1] ~= "tablet" and s[1] ~= "tv" then
			press[button(body().Cards.Outfits)]() task.wait(0.05)
			grab(s[1] .. "_fantasias", panels)
			if s[1] ~= "celular_en" then
				StorePanel.Toggle() settle()
				StorePanel.Open("Dances") task.wait(0.1)
				grab(s[1] .. "_dancas", panels)
			end
		end
		StorePanel.Toggle() settle()
		DanceWheel.Open() task.wait(0.05)
		grab(s[1] .. "_roda", wheels)
		DanceWheel.Close()
		local finger = s[1] ~= "pc" and s[1] ~= "tv"
		_G.Tela.UserInputService.TouchEnabled = finger
		StoreOffer.Show("Money") task.wait(0.05)
		local offer = offers.Offer
		local k = offer:FindFirstChildOfClass("UIScale").Scale
		-- o cartão, o X e o "não mostrar", em pontos da tela, onde ele para de verdade
		local L, at = Config.UI.Offer, offer.Position
		local function place(o, px, py) -- o canto e o tamanho de um filho direto do cartão
			local size = Vector2.new((o.Size.X.Scale * offer.Size.X.Offset + o.Size.X.Offset) * k, (o.Size.Y.Scale * offer.Size.Y.Offset + o.Size.Y.Offset) * k)
			local x = px + (o.Position.X.Scale * offer.Size.X.Offset + o.Position.X.Offset) * k - o.AnchorPoint.X * size.X
			local y = py + (o.Position.Y.Scale * offer.Size.Y.Offset + o.Position.Y.Offset) * k - o.AnchorPoint.Y * size.Y
			return { x, y, x + size.X, y + size.Y }
		end
		local w, h = offer.Size.X.Offset * k, offer.Size.Y.Offset * k
		local x0, y0 = at.X.Offset - w, at.Y.Offset - h / 2
		local mine_ = { { x0, y0, x0 + w, y0 + h }, place(offer.Buy, x0, y0), place(offer.Close, x0, y0), place(offer.Hide, x0, y0) }
		-- o que já mora na tela (Shared/HudLayout): o cartão não pode ficar em cima, senão a pessoa toca em comprar sem querer
		local HudLayout = require(Shared.HudLayout)
		local E, R = Config.UI.Escape, Config.Route.Card
		local see = { W = view.X, H = view.Y, Touch = finger, Scale = k, Inset = UIKit.TOP_INSET, Dock = HudLayout.Slot(finger, k), DockW = HudLayout.DockWidth(6, finger, k) }
		local lay = HudLayout.Of(see)
		local function box(q) return { q.X, q.Y, q.X + q.W, q.Y + q.H } end
		local taken = { botoes = box(lay.Row), dinheiro = box(lay.Stats), armas = box(lay.Dock), rota = { view.X / 2 - R.W * k / 2, lay.CenterTop, view.X / 2 + R.W * k / 2, lay.CenterTop + R.H * k } }
		if finger then taken.atacar = box(HudLayout.Attack(see)) end
		local right, low, tall = HudLayout.Escape(see)
		local b = k * (if finger then E.TouchMul else 1)
		local long, side = (E.Size * 3 + E.Gap * 2) * b, E.Size * b
		taken.fuga = { view.X - right - (if tall then side else long), view.Y - low - (if tall then long else side), view.X - right, view.Y - low }
		local over = {}
		for name, t in taken do
			for _, m in mine_ do if m[1] < t[3] and t[1] < m[3] and m[2] < t[4] and t[2] < m[4] and not table.find(over, name) then table.insert(over, name) end end
		end
		local fit = { math.floor(x0), math.floor(y0), math.floor(x0 + w), math.floor(mine_[4][4]), math.floor(L.Close * k), table.concat(over, " ") }
		r.offerFits[s[1]] = fit
		grab(s[1] .. "_oferta", offers)
		if s[1] ~= "tablet" and s[1] ~= "tv" then
			StoreOffer.Show("Kit") task.wait(0.05)
			grab(s[1] .. "_oferta_kit", offers)
			StoreOffer.Try("Pombo") task.wait(0.05)
			grab(s[1] .. "_provando", offers)
		end
		StoreOffer.Close()
		_G.Tela.UserInputService.TouchEnabled = false
		task.wait(0.05)
	end
	Locale.Set("pt")

	---------------------------------------------------------------------
	-- o canto da tela: o botão da LOJA, o relógio do turbo e o da festa (a DANÇA mora dentro do MENU: menu_tela_spec)
	---------------------------------------------------------------------
	local Hud = require(Client.Hud)
	local hudGui = Instance.new("ScreenGui")
	hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
	for k, v in { MaxStamina = 100, Stamina = 82, BaseWalkSpeed = 28.8 } do me:SetAttribute(k, v) end
	Hud.Mount(hudGui)
	local bought = 0
	Hud.OnStore = function() bought += 1 end
	Hud.Update(state)
	task.wait(0.3)
	press[hudGui.Left.Store]()
	r.hudStore = bought
	local function tag(name) return hudGui.Stats:FindFirstChild(name, true) end
	r.hudCalm = { tag("Party").Visible }
	player:SetAttribute("TurboLeft", 581)
	Workspace:SetAttribute("PartyUntil", Workspace:GetServerTimeNow() + 272)
	task.wait(0.5)
	r.hudParty = { tag("Party").Visible, tag("Party").Text }
	local screenOf = Hud.Screen
	for _, d in hudGui.Stats:GetDescendants() do if d:IsA("TextLabel") and string.find(d.Text, "9:41", 1, true) then r.hudTurbo = d.Text r.turboColor = d.TextColor3:ToHex() me:SetAttribute("Carrying", 900) r.turboPaused = d.TextColor3:ToHex() me:SetAttribute("Carrying", 0) end end
	for _, s in SIZES do
		view = Vector2.new(s[2], s[3])
		_G.Tela.UserInputService.TouchEnabled = s[1] ~= "pc" and s[1] ~= "tv"
		for _, o in hudGui:GetDescendants() do if o:IsA("UIScale") and o:GetAttribute("Base") then UIKit.autoScale(o.Parent, o:GetAttribute("Mul")) end end
		-- aqui o ScreenGui mede 800 x 600 sempre: a foto usa o tamanho da vez, com a mesma conta do jogo
		Hud.Screen = function() return { W = view.X, H = view.Y, Touch = _G.Tela.UserInputService.TouchEnabled, Scale = UIKit.currentScale(), Inset = UIKit.TOP_INSET, Dock = 0, DockW = 0 } end
		Hud.Place()
		grab(s[1] .. "_canto", hudGui)
	end
	Hud.Screen = screenOf
	player:SetAttribute("TurboLeft", nil)
	Workspace:SetAttribute("PartyUntil", nil)
	task.wait(0.5)
	r.hudOff = tag("Party").Visible == false

	---------------------------------------------------------------------
	-- a festa: o cartaz com o nome, e a festa de alguém no meio de outra recomeça
	---------------------------------------------------------------------
	local Party = require(Client.PartyFX)
	r.rockets = #_G.Tela.Rockets
	calm(false)
	for _, s in { { "pc_festa", 1280, 720, "pt" }, { "celular_festa", 750, 381, "pt" }, { "celular_en_festa", 750, 381, "en" }, { "empe_festa", 390, 844, "pt" } } do
		view = Vector2.new(s[2], s[3])
		Locale.Set(s[4])
		Party.Start(playerGui, { Name = "Bia_Relampago", Seconds = 3 })
		task.wait(1.1)
		local gui
		r.parties = 0
		for _, g in playerGui:GetChildren() do if g.Name == "AvenidaParty" then gui = g r.parties += 1 end end
		if s[1] == "pc_festa" then r.partyText = { gui.PartyTitle.Text.Text, gui.PartyBy.Text.Text } end
		grab(s[1], gui)
	end
	Locale.Set("pt")
	r.rockets = #_G.Tela.Rockets - r.rockets
	Party.Start(playerGui, { Name = 5 }) Party.Start(playerGui, nil) Party.Pose(nil) Party.Pose({ Model = me })
	task.wait(6.5)
	r.partyGone = playerGui:FindFirstChild("AvenidaParty") == nil
	pump:Disconnect()
end)
if not ok then r.err = tostring(err) end
playerGui:Destroy() map:Destroy() plots:Destroy() Client:Destroy()
return game:GetService("HttpService"):JSONEncode(out)
"""


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + "loja de Robux: " + text)

    get = result["r"].get
    row(not get("err"), f"a tela monta sem erro {get('err') or ''}")
    # só três com número
    ids = [n for n in store_ids() + gift_ids() if n]  # (0 = o dono ainda não criou: não aparece)
    row(len(ids) >= 45 and len(gift_ids()) == 22 and len(ids) == len(set(ids)) and min(ids) > 1e9, f"as vendas têm número do Roblox, nenhum repetido ({len(set(ids))}; à espera de número: {(store_ids() + gift_ids()).count(0)})")
    row(get("today") == ["Vip", "Skate", "Party"] and get("todayTabs") is False, f"o que não tem número do Roblox não aparece, e três cabem numa página só ({get('today')})")
    row(get("todayPrices") == ["129", "99", "49"], f"o preço é o que o Roblox respondeu, e o do Config enquanto ele não responde ({get('todayPrices')})")
    row(get("todayTerm") == ["PARA SEMPRE", "POR 5 MIN"], f"cada cartela diz por quanto tempo ({get('todayTerm')})")
    row(get("todayOrders") == "Buy Vip Buy Skate Buy Party" and get("refused") == 1, f"cada botão pede a compra ao servidor, e a recusa vira aviso ({get('todayOrders')})")
    vip = get("vipDoll") or [0, 0]
    row(vip[0] >= 15 and vip[1] > 0.1, f"o boneco da própria pessoa dança na cartela do VIP (peças, quanto a mão andou: {vip})")
    row(get("wheelToday") == "Dono=129 Varal Ventilador" and get("wheelAsk") == "Dance Ventilador" and get("wheelShut") is True,
        f"a roda de hoje: as duas de graça e a do VIP com o preço; tocar pede a dança e fecha ({get('wheelToday')}, {get('wheelAsk')})")
    # cheia
    row(get("full") == ["Kit Money Train Turbo Party", "Cash1 Cash2 Cash3 Cash4", "Vip Skate Outfits Dances Trails"], f"com tudo criado: três páginas ({get('full')})")
    row(get("kit") == ["186", "79"], f"o kit mostra a soma de verdade do que vem nele ({get('kit')})")
    row("malote" in (get("turboSays") or "") and "10" in (get("turboSays") or ""), f"o TURBO diz antes da compra que com o malote a velocidade é a normal, e por quanto tempo ({get('turboSays')})")
    for name, what in (("kitDoll", "do kit"), ("trailDoll", "do rastro"), ("wheelDoll", "da roda")):
        d = get(name) or [0, 0]
        row(d[0] >= 15 and d[1] > 0.1, f"o boneco {what} se mexe ({d})")
    o = get("outfits") or ["", 0, "", 0]
    row(o[0] == "VOVÓ DO CRIME" and o[2] == "VIRA-LATA CARAMELO" and o[1] > 4 and o[3] > 4 and o[1] != o[3], f"tocar numa fantasia veste o boneco do palco ({o})")
    row((get("outfitBuy") or "").endswith("69 PARA SEMPRE") and get("outfitOrder") == "Buy Caramelo", f"o botão diz o preço e que é para sempre ({get('outfitBuy')}, {get('outfitOrder')})")
    row(get("trying") == [True, True, True, "VIRA-LATA CARAMELO"] and get("tryGone") is True and get("tryCard") is True,
        f"PROVAR fecha a loja, veste a pessoa só nesta tela, mostra o preço do lado e sai sozinho ({get('trying')}, {get('tryGone')}, {get('tryCard')})")
    dance, stop = get("danceTry") or [0, False], get("danceStop") or [99, True]
    row(dance[0] > 60 and dance[1] is True and stop[1] is False and stop[0] < dance[0] / 3, f"a dança em prova mexe o corpo, com a sanfona na mão, e para ({dance}, {stop})")
    row(get("wear") == ["VESTIR", False, "TIRAR", "Wear Ninja"], f"a fantasia comprada: vestir e tirar, sem PROVAR ({get('wear')})")
    row(get("dance") == ["Dance Pombo", True], f"a dança comprada fecha a loja e dança ({get('dance')})")
    row(get("done") == ["LIGADO", "É SEU!"], f"o DINHEIRO 2x comprado diz que está ligado ({get('done')})")
    row(get("style") == ["Style Fogo", "EM USO"], f"os estilos do skate continuam ({get('style')})")
    row(get("left") == 0 and (get("preLeft") or 99) <= 2, f"dez aberturas e nada sobra na tela nem rodando ({get('left')}, {get('preLeft')})")
    row(get("wheel") == "Britadeira=49 Dono=129 Pombo=49 Posto=49 Sanfona=49 Varal Ventilador" and get("wheelTry") == "BONECO DE POSTO",
        f"a roda cheia: seis em volta, quatro com preço; tocar numa que não é dele é provar ({get('wheel')}, {get('wheelTry')})")
    row("VipPose" in (get("wheelVip") or "") and "Dono " in (get("wheelVip") or "") and get("wheelPose") == "Pose", f"quem tem o VIP ganha a dança e continua com a pose ({get('wheelVip')}, {get('wheelPose')})")
    # o 4x, as malas de dinheiro e dar de presente
    robux = "\ue002"
    row(get("newOnes") == (store_ids() + gift_ids()).count(0) and get("pages") == [True, True, True], f"o 4x e as malas à venda: três páginas ({get('newOnes')} números de mentira, {get('pages')})")
    row(get("two") == ["199", True, True], f"quem não tem nada vê o DINHEIRO 2x, com o DAR DE PRESENTE; a FESTA não se dá ({get('two')})")
    four = get("four") or [None] * 5
    row(four[:4] == [True, "399", "2x", "4x"] and "4 vezes" in (four[4] or "") and get("fourOrder") == "Buy Money4" and get("fourMine") == ["LIGADO", "É SEU!"],
        f"comprou o 2x: a cartela vira a do 4x, com o preço dela; comprou o 4x: É SEU ({four}, {get('fourOrder')}, {get('fourMine')})")
    row(get("cash") == ["$780K 29", "$3.51M 79", "$9.36M 179", "$3.16SX 399"], f"cada mala mostra quanto dá para esta pessoa, até sextilhões, e o preço ({get('cash')})")
    who = get("who") or [None] * 5
    row(who == ["Who Cash2", "PipocaDoida", "recebe $540K", "JÁ TEM", "ENTRANDO"] and "id=156" in (get("whoFace") or "") and get("whoNo") is True, f"a lista tem a foto, o nome, o que a pessoa recebe e por que não pode ({who})")
    sure = get("sure") or [""] * 4
    row("MALA DE NOTAS para PipocaDoida" in sure[0] and "79" in sure[0] and sure[1] == "recebe $540K" and robux in sure[2] and sure[3] == 1, f"a pergunta diz o quê, para quem e por quanto, antes de qualquer pedido ({sure})")
    row(get("gave") == ["Gift Cash2 156", True], f"o DAR pede ao servidor, com a pessoa certa, e a loja volta ({get('gave')})")
    row(get("bag") == ["PRESENTE GUARDADO: VIP", "Já está pago: é só entregar", "ENTREGAR", "Hand Vip 156"], f"o presente guardado se entrega sem preço ({get('bag')})")
    row(get("got") == ["de PipocaDoida", "COFRE CHEIO", "+$9.36M"] and get("gotGone") is True, f"quem recebe vê quem deu e o que veio, e o cartão sai sozinho ({get('got')})")
    # a oferta
    row(get("offerTutorial") is False, f"nenhuma oferta no tutorial ({get('offerTutorial')})")
    home, nxt = get("offerHome") or [False, 0], get("offerNext") or [False, 0, 0]
    row(home[0] == "KIT DO LADRÃO" and get("offerClosed") is False, f"parado na base: um cartão, que fecha no X ({home}, {get('offerClosed')})")
    words = get("offerWords") or ["", "", "", ""]
    row("Robux" in words[2] and words[3] == "79" and get("offerBuy") == "Buy Kit", f"o cartão diz o que dá, por quanto tempo e que é Robux ({words}, {get('offerBuy')})")
    row(get("offerEarly") == "nada", f"o botão do preço não pega o dedo que já estava ali quando o cartão chegou ({get('offerEarly')})")
    row(nxt[0] not in (False, "KIT DO LADRÃO") and nxt[2] >= 2.8, f"a próxima só depois do respiro de 3 s, e é outra coisa ({nxt})")
    row(get("offerChased") is False and get("offerCarry") is False, f"começou a perseguição ou pegou o malote: o cartão sai na hora ({get('offerChased')}, {get('offerCarry')})")
    a = get("offerApart") or [None, None, [None, 0]]
    row(a[:2] == [False, False] and a[2][0] and 1 <= a[2][1] <= 4, f"com o bilhete do amanhã na tela a oferta espera, e não vem logo atrás dele ({a})")
    soon, late = get("offerSoon") or [True, 0], get("offerDelivery") or [False, 0]
    row(soon[0] is False and late[0] == "DINHEIRO 2x", f"depois de uma entrega boa, com calma: o DINHEIRO 2x ({soon}, {late})")
    party = get("offerParty") or [False, True, True, [False, 0]]
    row(party[0] and party[1] is False and party[2] is False and party[3][0] and party[3][1] >= 0.4, f"com a festa do álbum na tela a oferta sai da frente, e a da entrega espera ela acabar ({party})")
    row(get("offerQuiet") == ["Quiet", False] and (get("offerHushed") or [1])[0] is False, f"\"não mostrar hoje\" vale na hora ({get('offerQuiet')}, {get('offerHushed')})")
    fits = get("offerFits") or {}
    wide = {"pc": 1280, "celular": 750, "celular_en": 750, "empe": 390, "tablet": 1375, "tv": 1920}
    high = {"pc": 720, "celular": 381, "celular_en": 381, "empe": 844, "tablet": 1032, "tv": 1080}
    # no computador, na televisão e no tablet, à direita; no celular, à esquerda: deitado, sem passar do boneco
    bad_fit = [k for k, (x, top, right, low, touch, over) in fits.items() if over or x < 8 or top < 40 or right > wide[k] - 8 or low > high[k] or touch < 45
               or (right > wide[k] / 2 - 30 if k.startswith("celular") else k != "empe" and x < wide[k] * 0.62)]
    row(len(fits) == 6 and not bad_fit, f"o cartão fica de um lado, sem tapar o meio nem encostar em botão nenhum, nos seis tamanhos ({fits})")
    # o canto da tela e a festa
    row(get("hudStore") == 1, "o botão LOJA fica na tela, do lado do MENU, e abre a loja")
    row(get("hudTurbo") == "2x 9:41" and get("turboColor") != get("turboPaused"), f"o relógio do turbo aparece, e se apaga com o malote ({get('hudTurbo')}, {get('turboColor')}, {get('turboPaused')})")
    row(get("hudCalm") == [False] and (get("hudParty") or [False, ""])[0] is True and re.match(r"2x 4:3[12]$", (get("hudParty") or [0, ""])[1]) is not None and get("hudOff") is True,
        f"o relógio da FESTA 2x aparece só durante a festa ({get('hudParty')})")
    row(get("parties") == 1 and get("partyText") == ["FESTA NA AVENIDA!", "dinheiro em dobro, por conta de Bia_Relampago"], f"a festa: um cartaz por vez, com o nome de quem deu ({get('partyText')})")
    row((get("rockets") or 0) >= 6 and get("partyGone") is True, f"os foguetes estouram e a festa some sozinha ({get('rockets')})")
    sliced, tight = screens_check.skin_fit(result.get("shots") or {})
    row(sliced > 100 and not tight, f"as bordas do kit cabem em tudo ({sliced} imagens; apertadas: {tight[:6]})")
    errors = [q["text"][:200] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Store|Doll|Dance|PartyFX|PanelKit|Hud)", q["text"])][:4]
    row(not errors, f"o Output fica sem erro nem aviso {errors}")
    return lines, bad


LAST = {}


def run():
    result = game_check.run_one("da loja de Robux", build_script(), "240s")
    if result is None:
        return ["FALHOU loja de Robux: a corrida não completou"], 1
    LAST.update(result)
    return check(result)


def main():
    if "--script" in sys.argv:
        print(build_script())
        return 0
    lines, bad = run()
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(LAST, f, ensure_ascii=False)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
