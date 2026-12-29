#!/usr/bin/env python3
"""
Confere as missões do dia e o cartão de 7 carimbos num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/missoes_check.py              # as duas partes (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/missoes_check.py --servidor   # só o servidor
    python3 avenida/tools/smoke/missoes_check.py --telas      # só as telas (com --dump <a.json> guarda as árvores para desenhar)
    python3 avenida/tools/smoke/missoes_check.py --servidor --script   # só imprime o script Luau que seria enviado

Servidor: os módulos de verdade de avenida/src no lugar dos do lugar publicado e as lojinhas montadas pelo gerador de agora. Um ladrão de
mentira (tabela com UserId e um corpo R15 ancorado) assalta caixas e vitrines, corre na esteira, compra uma melhoria e despista a polícia
pelo código do jogo: são os ganchos dos outros sistemas que contam as missões. O perfil é uma tabela daqui: nenhum DataStore é tocado. O
relógio das datas (a meia-noite e o 7 de janeiro) é de mentira, no mesmo Missions.Make que o jogo usa.
Telas: o mesmo motor do screens_check, com o kit vestido: o mural nos seis tamanhos, os avisos, o cartão, os pedidos e a vez de cada um.
Não exercitado aqui: o toque de uma pessoa, o som e o save de verdade.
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

TELAS = r"""
local ok, err = pcall(function()
	Locale.Set("pt")
	player:SetAttribute("LessMotion", true)
	local asked, reply = {}, { ok = true }
	_G.Tela.Missions = { InvokeServer = function(_, which)
		table.insert(asked, tostring(which))
		if reply.wait then task.wait(reply.wait) end
		if reply.error then error("a rede caiu") end
		return reply.ok, reply.data
	end }
	local Phone, Board, Hud, Missions, Turn = require(Client.PhonePanel), require(Client.MissionBoard), require(Client.Hud), require(Client.Missions), require(Client.ScreenTurn)
	local Rules, Formulas = require(Shared.MissionRules), require(Shared.Formulas)
	local income = Formulas.FarmIncome(5) -- o exemplo: máquina no nível 5, com a arma da zona 3 (Deserto)
	local pay = Rules.Money(Config.Missions.PaySeconds, income)
	r.pay = pay
	local WEAPONS = { Soco = 1, Chinelo = 1, TacoMadeira = 1, PeDeCabra = 1 }
	local function m(kind, goal, have, paid, icon, money) return { Kind = kind, Goal = goal, Have = have, Paid = paid, Money = money or pay, Icon = icon } end
	local DAY = 5 * 3600 + 12 * 60
	local big = Rules.Money(Config.Missions.PaySeconds, Formulas.FarmIncome(10))
	local STATES = {
		misto = { Left = DAY, Kit = "wait", List = { m("Vitrine", 2, 1, false), m("Dinheiro", 6000, 6000, false), m("Caixas", 3, 3, true, "posto") } },
		outras = { Left = DAY, Kit = "wait", List = { m("Fuga", 1, 1, false), m("Esteira", 60, 35, false), m("Melhorar", 1, 1, true) } },
		pronto = { Left = 47 * 60, Kit = "ready", List = { m("Vitrine", 2, 2, true), m("Fuga", 1, 1, true), m("Melhorar", 1, 1, true) } },
		novo = { Left = 23 * 3600 + 58 * 60, Kit = "wait", List = { m("Caixas", 3, 0, false, "posto"), m("Dinheiro", 6000, 0, false), m("Esteira", 60, 0, false) } },
		forte = { Left = DAY, Kit = "wait", List = { m("Caixas", 3, 3, false, "relojoaria", big), m("Dinheiro", 160000, 98500, false, nil, big), m("Fuga", 1, 0, false, nil, big) } },
		pago = { Left = DAY, Kit = "paid", List = { m("Vitrine", 2, 2, true), m("Fuga", 1, 1, true), m("Melhorar", 1, 1, true) } },
		todas = { Left = DAY, Kit = "wait", List = { m("Melhorar", 1, 0, false), m("Fuga", 1, 0, false), m("Vitrine", 2, 0, false) } },
	}
	local VIEWS = { pc = Vector2.new(1280, 720), celular = Vector2.new(750, 381), empe = Vector2.new(390, 844), iphone = Vector2.new(832, 440), tablet = Vector2.new(1180, 820), tv = Vector2.new(1920, 1080) }
	local function screen(name)
		view = VIEWS[name]
		_G.Tela.UserInputService.TouchEnabled = name ~= "pc" and name ~= "tv"
	end
	local function board(size, state, name, lang)
		screen(size)
		Locale.Set(lang or "pt")
		Phone.Update(snapshot({ Missions = STATES[state], Weapons = WEAPONS }))
		Phone.Toggle("Missions")
		task.wait(0.25)
		shot(name)
		Phone.Toggle()
		settle()
		Locale.Set("pt")
	end
	-- o mural: as fotos, e os apertados (seis tamanhos, os números mais compridos, o kit já pego, o inglês)
	for _, s in { { "pc", "misto" }, { "celular", "misto" }, { "empe", "outras" }, { "pc", "pronto" }, { "empe", "pronto" }, { "celular", "novo" }, { "pc", "outras" }, { "pc", "todas" } } do
		board(s[1], s[2], "missoes_" .. s[1] .. "_" .. s[2])
	end
	for _, s in { { "iphone", "misto" }, { "tablet", "outras" }, { "tv", "misto" }, { "celular", "forte" }, { "empe", "forte" }, { "celular", "pago" }, { "empe", "pago" }, { "celular", "pronto" } } do
		board(s[1], s[2], "x_missoes_" .. s[1] .. "_" .. s[2])
	end
	for _, s in { { "celular", "misto" }, { "pc", "outras" }, { "empe", "novo" }, { "celular", "pronto" }, { "pc", "todas" } } do
		board(s[1], s[2], "x_missoes_" .. s[1] .. "_" .. s[2] .. "_en", "en")
	end
	-- a aba dos golpes: a outra placa troca a página sem fechar; Show passa para as missões com o mural já aberto
	for _, name in { "pc", "empe" } do
		screen(name)
		Phone.Update(snapshot({ Missions = STATES.misto, Weapons = WEAPONS }))
		Phone.Toggle("Heists")
		task.wait(0.25)
		shot("golpes_" .. name)
		if name == "pc" then
			local body = panels.PhoneScrim.Phone.Body
			press[panels.PhoneScrim.Phone.Tabs.TabMissions]()
			task.wait(0.1)
			r.switched = body:FindFirstChild("Missions") ~= nil and body:FindFirstChild("Tiles") == nil
			press[panels.PhoneScrim.Phone.Tabs.TabHeists]()
			task.wait(0.1)
			Phone.Show("Missions")
			task.wait(0.1)
			r.shown = panels.PhoneScrim.Phone.Body == body and body:FindFirstChild("Missions") ~= nil
		end
		Phone.Toggle()
		settle()
	end
	screen("pc")
	Phone.Show("Missions") task.wait(0.1)
	r.showOpens = panels.PhoneScrim.Phone.Body:FindFirstChild("Missions") ~= nil
	Phone.Toggle() settle()
	-- abre sozinho nas missões quando tem prêmio; sem State.Missions fica como era
	Phone.Toggle() task.wait(0.1)
	r.opensOnPrize = panels.PhoneScrim.Phone.Body:FindFirstChild("Missions") ~= nil
	Phone.Toggle() settle()
	Phone.Update(snapshot()) Phone.Toggle() task.wait(0.1)
	r.asBefore = panels.PhoneScrim.Phone:FindFirstChild("Tabs") == nil and panels.PhoneScrim.Phone.TitlePlate.Visible and panels.PhoneScrim.Phone.Body:FindFirstChild("Tiles") ~= nil
	Phone.Toggle() settle()

	-- a coluna dos avisos, por cima da tela do jogo, no lugar de verdade (ClientMain: meio do alto)
	local hudGui = Instance.new("ScreenGui")
	hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
	for k, v in { MaxStamina = 120, Stamina = 98 } do body:SetAttribute(k, v) end
	player.CharacterAdded = signal()
	Hud.Mount(hudGui)
	task.wait(0.3)
	local T = Config.UI.Toast
	local function column(name)
		screen(name)
		for _, o in { hudGui.Left, hudGui.Stats, hudGui.Stamina, hudGui.Right } do UIKit.autoScale(o) end
		Hud.Place()
		local made = UIKit.create("Frame", { Name = "Toasts", AnchorPoint = Vector2.new(0.5, 0), BackgroundTransparency = 1, Position = UDim2.new(0.5, 0, 0, math.max(Hud.CenterTop(), UIKit.TOP_INSET + T.Margin)), Size = UDim2.fromOffset(T.Width, (T.Height + T.Gap) * T.Max), Parent = hudGui }, {
			UIKit.create("UIListLayout", { Padding = UDim.new(0, T.Gap), SortOrder = Enum.SortOrder.LayoutOrder, HorizontalAlignment = Enum.HorizontalAlignment.Center }),
		})
		UIKit.autoScale(made)
		return made
	end
	local LATE = { items = { { kind = "Money", amount = 2 * pay }, { kind = "Smoke", amount = 1 }, { kind = "Banana", amount = 1 } } }
	local host, order, opened = nil, 0, 0
	local function start()
		Missions.Start({ Host = host, Order = function() order += 1 return order end, Open = function() opened += 1 Phone.Show("Missions") end })
	end
	local function done(kind) return { Kind = kind, Goal = 2, Money = pay, Icon = nil } end
	local function call() return host:FindFirstChild("MissionCall") end
	local function said() local c = call() return c and c.Title.Text .. " | " .. c:FindFirstChild("Text").Text end
	local function waitFor(fn, secs) local t = os.clock() while not fn() and os.clock() - t < secs do task.wait(0.05) end return fn() end
	for _, name in { "pc", "celular", "empe" } do
		host = column(name)
		start()
		Hud.Update(snapshot({ Wallet = 8420, Income = income, Missions = STATES.misto }))
		Missions.SetSnapshot(snapshot({ Missions = STATES.misto }))
		Missions.On("MissionDone", done("Dinheiro"))
		waitFor(call, 2) task.wait(0.2)
		out.shots["aviso_" .. name] = { w = view.X, h = view.Y, lang = "pt", tree = round(dump(hudGui)) }
		r["badge_" .. name] = (Hud.Waiting().Missions or 0) > 0 and hudGui.Left.Menu:FindFirstChild("Badge", true).Visible
		host:Destroy()
		host = column(name)
		start()
		Missions.On("MissionLate", LATE)
		waitFor(call, 2) task.wait(0.2)
		out.shots["guardado_" .. name] = { w = view.X, h = view.Y, lang = "pt", tree = round(dump(hudGui)) }
		for _, junk in hudGui:GetChildren() do if junk.Name == "Confetti" then junk:Destroy() end end
		host:Destroy()
		host = column(name)
		start()
		Missions.SetSnapshot(snapshot({ Tutorial = 5 }))
		Missions.SetSnapshot(snapshot({ Tutorial = 6, Missions = STATES.novo }))
		waitFor(call, 2) task.wait(0.2)
		out.shots["novas_" .. name] = { w = view.X, h = view.Y, lang = "pt", tree = round(dump(hudGui)) }
		host:Destroy()
	end
	Hud.Update(snapshot({ Missions = STATES.novo }))
	r.noBadge = (Hud.Waiting().Missions or 0) == 0

	-- os avisos: um por vez, cada um na hora dele; tocar abre as missões
	Config.UI.Missions.Notice.Life = 1.2
	host = column("pc")
	start()
	Missions.SetSnapshot(snapshot({ Missions = STATES.misto }))
	local names = {}
	local waits = {}
	for name, block in {
		fuga = function(on) player:SetAttribute("Chased", if on then true else nil) end,
		malote = function(on) body:SetAttribute("Carrying", if on then 300 else 0) end,
		alarme = function(on) _G.Tela.Alarm.On = on end,
		tutorial = function(on) player:SetAttribute("Tutorial", if on then 2 else nil) end,
		botao = function(on) if on then _G.Tela.ProximityPromptService.PromptButtonHoldBegan:Fire(nil, player) else _G.Tela.ProximityPromptService.PromptButtonHoldEnded:Fire(nil, player) end end,
		titulo = function(on) if on then local g = Instance.new("ScreenGui") g.Name, g.Parent = "AvenidaTitle", playerGui else playerGui.AvenidaTitle:Destroy() end end,
		painel = function(on) if on then Phone.Toggle("Heists") else Phone.Toggle() settle() end end,
		natal = function(on) if on then UIKit.create("Frame", { Name = "NatalCall", Parent = host }) else host.NatalCall:Destroy() end end,
	} do
		block(true)
		Missions.On("MissionDone", done("Vitrine"))
		task.wait(0.7)
		if call() then table.insert(waits, name) end
		block(false)
		if not waitFor(call, 1.5) then table.insert(waits, name .. " (não voltou)") end
		if call() then press[call()] = nil call():Destroy() end
		task.wait(0.3)
	end
	r.waits = table.concat(waits, ", ")
	Missions.On("MissionDone", done("Vitrine"))
	Missions.On("MissionDone", done("Fuga"))
	Missions.On("MissionDone", done("Caixas")) -- já paga no State: não aparece
	Missions.On("MissionDone", { Kind = "Inventada" })
	Missions.On("MissionDone", nil)
	local most = 0
	local began = os.clock()
	repeat
		local count = 0
		for _, c in host:GetChildren() do if c.Name == "MissionCall" and c.Visible then count += 1 end end
		most = math.max(most, count)
		local now = said()
		if now and names[#names] ~= now then table.insert(names, now) end
		task.wait(0.05)
	until os.clock() - began > 5
	r.calls, r.callsAtOnce, r.callsLeft = names, most, call() ~= nil
	local Notice, passed = Board.Notice, nil -- o toque: a função que o aviso recebeu
	Board.Notice = function(h, o, notice) passed = notice return Notice(h, o, notice) end
	Phone.Update(snapshot({ Missions = STATES.misto }))
	Missions.On("MissionDone", done("Vitrine"))
	waitFor(call, 2)
	passed.Press()
	task.wait(0.2)
	r.tapOpens = opened == 1 and panels:FindFirstChild("PhoneScrim") ~= nil and find("Mission1") ~= nil
	Phone.Toggle() settle()
	waitFor(function() return not call() end, 3)
	-- o prêmio de ontem engole os avisos que ainda esperavam a vez
	player:SetAttribute("Chased", true)
	Missions.On("MissionDone", done("Vitrine"))
	Missions.On("MissionLate", LATE)
	player:SetAttribute("Chased", nil)
	waitFor(call, 2)
	local late = call()
	r.late = late and late.Title.Text .. " | " .. late:FindFirstChild("Text").Text .. " " .. late.Amount1.Text .. " " .. late.Amount2.Text .. " " .. late.Amount3.Text
	r.lateArt = late and late.Face.Icon.Image == AssetIds.malote and late.Item2.Image == AssetIds.fumaca and late.Item3.Image == AssetIds.casca_banana
	waitFor(function() return not call() end, 4)
	task.wait(0.6)
	r.lateOnly = call() == nil
	-- acabou o tutorial: elas se apresentam uma vez, quando a lista chega, e o toque abre o quadro
	passed = nil
	r.news = {}
	Missions.SetSnapshot(snapshot({ Tutorial = 5 })) task.wait(0.4)
	Missions.SetSnapshot(snapshot({ Tutorial = 6 })) task.wait(0.4)
	table.insert(r.news, call() == nil)
	Missions.SetSnapshot(snapshot({ Tutorial = 6, Missions = STATES.novo }))
	waitFor(call, 2)
	table.insert(r.news, said() or "nada")
	opened = 0
	if passed then passed.Press() end
	task.wait(0.2)
	table.insert(r.news, opened == 1 and panels:FindFirstChild("PhoneScrim") ~= nil and find("Mission1") ~= nil)
	Phone.Toggle() settle()
	waitFor(function() return not call() end, 3)
	Missions.SetSnapshot(snapshot({ Tutorial = 6, Missions = STATES.novo })) task.wait(0.6)
	table.insert(r.news, call() == nil)
	Board.Notice = Notice

	-- os pedidos: o botão só pede, com o número da missão ou "Kit"; dois toques, um pedido; a resposta vira um aviso
	Phone.OnTake = Missions.Take
	local function toastSince(n) local list = {} for i = n + 1, #toasts do table.insert(list, toasts[i]) end return table.concat(list, " / ") end
	local function take(button, state, answer)
		table.clear(asked)
		for k in table.clone(reply) do reply[k] = nil end
		for k, v in answer do reply[k] = v end
		local before = #toasts
		Missions.SetSnapshot(snapshot({ Missions = STATES[state] }))
		Phone.Update(snapshot({ Missions = STATES[state] })) Phone.Toggle("Missions") task.wait(0.1)
		press[find(button).Primary]()
		press[find(button).Primary]()
		task.wait(0.5)
		press[find(button).Primary]() -- o State novo ainda não chegou: também não pede de novo
		task.wait(0.2)
		Phone.Toggle() settle()
		task.wait(1)
		return table.concat(asked, " ") .. " > " .. toastSince(before)
	end
	r.takeMoney = take("Mission2", "misto", { wait = 0.2, ok = true, data = { items = { { kind = "Money", amount = pay } } } })
	r.takeKit = take("Kit", "pronto", { ok = true, data = { items = { { kind = "Smoke", amount = 1 }, { kind = "Banana", amount = 1 } } } })
	r.takeKitFull = take("Kit", "pronto", { ok = true, data = { items = { { kind = "Money", amount = 900 }, { kind = "Banana", amount = 1 } } } })
	r.takeRefused = take("Mission2", "misto", { ok = false })
	r.takeBroken = take("Mission2", "misto", { error = true })
	-- o State novo refaz os papéis abertos só quando algo neles muda: depois do prêmio pago o botão some e o carimbo cai
	player:SetAttribute("LessMotion", nil)
	Phone.Update(snapshot({ Missions = STATES.misto })) Phone.Toggle("Missions") task.wait(0.1)
	local paper = find("Mission2")
	r.quietStamp = find("Mission3").Done:FindFirstChild("Slam") == nil -- o que já estava pago não cai de novo
	Phone.Update(snapshot({ Wallet = 999, Missions = STATES.misto })) task.wait(0.1)
	r.kept = paper.Parent ~= nil and find("Mission2") == paper
	Phone.Update(snapshot({ Missions = { Left = DAY, Kit = "wait", List = { STATES.misto.List[1], m("Dinheiro", 6000, 6000, true), STATES.misto.List[3] } } }))
	local mark = find("Mission2"):FindFirstChild("Done")
	r.redrawn = paper.Parent == nil and find("Mission2"):FindFirstChild("Primary") == nil and mark ~= nil and mark.Text.Text or false
	r.slams = mark ~= nil and mark:FindFirstChild("Slam") ~= nil and mark.Slam.Scale > 1.2
	task.wait(0.4)
	r.landed = mark ~= nil and math.abs(mark.Slam.Scale - 1) < 0.01
	-- o relógio das novas anda sozinho
	local clockNow = string.gsub(find("Next").Text, "\n", " ")
	r.clock = clockNow
	Phone.Toggle() settle()
	player:SetAttribute("LessMotion", true)

	-- o cartão: abre sozinho com a tela livre, uma vez; o botão e o X pedem o carimbo uma vez só
	for k in table.clone(reply) do reply[k] = nil end
	reply.ok, reply.data = true, { items = { { kind = "Money", amount = 180 * income } }, stamp = 3 }
	table.clear(asked)
	body:SetAttribute("Carrying", 300)
	Missions.SetSnapshot(snapshot({ Card = { Stamp = 2, Income = income } }))
	task.wait(2.2)
	r.cardWaits = find("DayCard") == nil
	body:SetAttribute("Carrying", 0)
	task.wait(1)
	r.cardCalm = find("DayCard") == nil -- um respiro com a tela livre antes de abrir
	r.cardOpens = waitFor(function() return find("DayCard") ~= nil end, 2)
	local before = #toasts
	local claim = press[find("Primary")]
	claim() claim()
	task.wait(0.4)
	r.cardStamped = find("Day3") ~= nil and find("Day3"):FindFirstChild("Stamp") ~= nil and find("Day3").Stamp.Band.Got.Text .. " " .. string.gsub(find("Keep").Text, "\n", " ") or false
	r.cardButton = find("Primary") == nil
	Missions.SetSnapshot(snapshot())
	task.wait(Config.UI.Missions.Card.Stay + 0.4)
	r.cardCloses = find("DayCard") == nil
	r.cardAsked = table.concat(asked, " ") .. " > " .. toastSince(before)
	task.wait(2.5)
	r.cardOnce = find("DayCard") == nil
	-- fechar no X também pega, e o State atrasado (ainda com o cartão) não o abre de novo. Um Missions novo a cada vez: o de cima descansa
	-- 30 s depois de pedir
	local CARD = { Stamp = 2, Income = income }
	local function fresh()
		local copy = Client.Missions:Clone()
		copy.Parent = Client
		local made = require(copy)
		made.Start({ Host = host, Order = function() return 1 end, Open = function() end })
		made.SetSnapshot(snapshot({ Card = CARD }))
		waitFor(function() return find("DayCard") ~= nil end, 4)
		return made
	end
	table.clear(asked)
	local second = fresh()
	PanelKit.CloseCurrent()
	second.SetSnapshot(snapshot({ Card = CARD }))
	task.wait(3)
	r.cardX = table.concat(asked, " ") == "Card" and find("DayCard") == nil
	second.SetSnapshot(snapshot())
	-- o servidor recusou: o cartão fecha, diz para tentar de novo e não insiste na hora
	table.clear(asked)
	reply.ok, reply.data = false, nil
	before = #toasts
	local third = fresh()
	press[find("Primary")]()
	task.wait(0.6)
	r.cardLater = find("DayCard") == nil
	task.wait(2.4)
	r.cardLater = r.cardLater and find("DayCard") == nil
	r.cardRefused = table.concat(asked, " ") .. " > " .. toastSince(before)
	third.SetSnapshot(snapshot())
	settle()
	-- as fotos do cartão: cada tamanho, o sétimo dia e o carimbo caindo
	for _, s in { { "pc", 2 }, { "celular", 2 }, { "empe", 2 }, { "iphone", 5 }, { "tablet", 3 }, { "tv", 0 }, { "celular", 4, 10 }, { "empe", 4, 5, "en" }, { "pc", 6 }, { "celular", 6, 10, "en" } } do
		screen(s[1])
		Locale.Set(s[4] or "pt")
		local open = Board.Card({ Stamp = s[2], Income = Formulas.FarmIncome(s[3] or 5) }, function() end)
		task.wait(0.25)
		shot("cartao_" .. s[1] .. "_" .. s[2] .. (if s[3] then "_m" .. s[3] else "") .. (if s[4] then "_" .. s[4] else ""))
		if s[2] == 2 then
			open.Stamped()
			task.wait(0.1)
			shot("carimbado_" .. s[1])
		end
		open.Close()
		settle()
	end
	Locale.Set("pt")
	r.left = #panels:GetChildren()
	hudGui:Destroy()
end)
if not ok then r.err = tostring(err) end
playerGui:Destroy() Client:Destroy()
return game:GetService("HttpService"):JSONEncode(out)
"""


def rows(title):
    lines = []

    def row(ok, text):
        lines.append((bool(ok), f"{'ok    ' if ok else 'FALHOU'} {title}: {text}"))

    return lines, row


def check_telas(result):
    lines, row = rows("telas")
    get = result["r"].get
    row(not get("err"), f"tudo monta sem erro {get('err') or ''}")
    row(get("switched") is True and get("shown") is True and get("showOpens") is True, "as duas placas trocam a página sem fechar, e o aviso leva direto às missões")
    row(get("opensOnPrize") is True and get("asBefore") is True, "com prêmio esperando o mural abre nas missões; sem missões no State ele fica como era")
    row(all(get(f"badge_{n}") is True for n in ("pc", "celular", "empe")) and get("noBadge") is True, "a bolinha do MENU conta a missão pronta, e deixa de contar sem ela")
    row(get("waits") == "", f"o aviso espera a fuga, o malote, o alarme, o tutorial, o botão segurado, o título, um painel e o aviso do Natal (furou: {get('waits') or 'nenhum'})")
    money = "{:,}".format(get("pay") or 0).replace(",", ".")
    row(get("calls") == [f"Pastel pra viagem | Deu bom! Pega ${money}", f"Foi o caramelo! | Deu bom! Pega ${money}"] and get("callsAtOnce") == 1 and get("callsLeft") is False,
        f"dois avisos, um de cada vez, e nenhum para o que já foi pago ou não existe ({get('calls')}, juntos: {get('callsAtOnce')})")
    row(get("tapOpens") is True, "tocar no aviso abre o mural nas missões")
    double = "{:,}".format(2 * (get("pay") or 0)).replace(",", ".")
    row(get("late") == f"A VÓ GUARDOU! | De ontem: ${double} x1 x1" and get("lateArt") is True and get("lateOnly") is True, f"o prêmio de ontem vem num aviso só ({get('late')})")
    row(get("news") == [True, f"MISSÕES DO DIA! | Cada uma paga ${money}", True, True], f"acabou o tutorial: as missões se apresentam uma vez, e o toque abre o quadro ({get('news')})")
    row(get("takeMoney") == f"2 > ${money} no bolso!", f"três toques em É MEU!, um pedido só ({get('takeMoney')})")
    row(get("takeKit") == "Kit > Kit malandro no bolso!" and get("takeKitFull") == "Kit > $900 + Casca de banana no bolso!", f"o kit ({get('takeKit')}; com a mochila cheia: {get('takeKitFull')})")
    row(get("takeRefused") == "2 > Calma! Tenta de novo." and get("takeBroken") == "2 > Calma! Tenta de novo.", f"recusado ou sem rede, a tela avisa ({get('takeRefused')}; {get('takeBroken')})")
    row(get("kept") is True and get("redrawn") == "TÁ PAGO!" and get("slams") is True and get("landed") is True and get("quietStamp") is True,
        f"o papel só é refeito quando muda; pago, o carimbo cai uma vez ({get('redrawn')})")
    row(get("clock") == "Fornada nova em 5 h 12 min", f"o relógio das novas ({get('clock')})")
    row(get("cardWaits") is True and get("cardCalm") is True and get("cardOpens") is True, "o cartão espera a pessoa largar o malote, dá um respiro e abre")
    third = "{:,}".format(round(1.5 * (get("pay") or 0))).replace(",", ".")
    row(get("cardAsked") in (f"Card > ${third} no bolso!",) or re.fullmatch(r"Card > \$[\d.]+ no bolso!", get("cardAsked") or ""), f"dois toques em CARIMBA!, um pedido ({get('cardAsked')})")
    row(get("cardStamped") == "PEGO! Valeu, freguês! Amanhã tem mais." and get("cardButton") is True and get("cardCloses") is True and get("cardOnce") is True,
        f"o carimbo cai, o cartão fecha sozinho e não volta ({get('cardStamped')})")
    row(get("cardX") is True, "fechar no X também pega, e um State atrasado não abre o cartão de novo")
    row(get("cardLater") is True and get("cardRefused") == "Card > Calma! Tenta de novo.", f"o servidor recusou: o cartão fecha, avisa e não insiste na hora ({get('cardRefused')})")
    row(get("left") == 0, f"nada sobra na tela ({get('left')})")
    sliced, tight = screens_check.skin_fit(result.get("shots") or {})
    row(sliced > 100 and not tight, f"as bordas do kit cabem em tudo ({sliced} imagens; apertadas: {tight[:6]})")
    errors = [q["text"][:200] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Missions|ClientMain|PanelKit|Hud|PhonePanel|Models)\]", q["text"])]
    row(not errors, f"o Output fica sem erro nem aviso {errors[:4]}")
    return lines


WANTED = ("Models", "Swaps", "Plots", "Bonus", "Economy", "Treadmill", "Carry", "ShopStock", "Loot", "Shops", "Museum", "Chase", "Police", "Missions")
ALWAYS = ("Registry", "Remotes", "Data", "RateLimit")
# as portas para as funções que só o Roblox chama (o fim do E, o pedido de compra): entram só no texto enviado
CHECK_DOOR = {
    "Shops": "Shops.Check = { Began = onHoldBegan, Triggered = onTriggered, Stations = stations }",
    "Loot": "Loot.Check = { Began = onHoldBegan, Triggered = onTriggered, Items = items }",
    "Economy": "Economy.Check = { Buy = handleBuy }",
}


def game_sources():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(WANTED) + list(ALWAYS)
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    for name, door in CHECK_DOOR.items():
        end = f"\nreturn {name}\n"
        if texts[name].count(end) != 1:
            raise SystemExit(f"Game/{name}.luau não termina em return {name} (atualize o missoes_check.py)")
        texts[name] = texts[name].replace(end, f"\n{door}\n{end}")
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def build_servidor():
    order = [s for s in game_check.systems() if s in WANTED]
    if set(order) != set(WANTED):
        raise SystemExit("o Main.server.luau não liga todos os sistemas que as missões ouvem")
    keep = 'Workspace:FindFirstChild("Drops"), Workspace:FindFirstChild("BigHeists") }'
    if museum_check.HEAD.count(keep) != 1:
        raise SystemExit("o começo do museum_check mudou (atualize o missoes_check.py)")
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources()),
        "local SYSTEMS = { " + ", ".join(json.dumps(s) for s in order) + " }",
        museum_check.HEAD.replace(keep, 'Workspace:FindFirstChild("Drops") }'),  # o museu do lugar publicado fica
        game_check.default_data(), SERVIDOR,
    ])


SERVIDOR = r"""
local Config = require(Shared.Config)
Config.Loot.Shine.Ouro.Chance, Config.Loot.Shine.ArcoIris.Chance = 0, 0 -- sem sorte aqui: o preço esperado é o normal (o sorteio é do dourados_check)
for name in table.clone(Config.Models) do
	if name ~= "Malote" then Config.Models[name] = nil end -- os modelos têm a conferência deles
end
local Registry = require(GameFolder.Registry)
Registry.Remotes = require(GameFolder.Remotes)
Registry.Data = require(GameFolder.Data)
Registry.RateLimit = require(GameFolder.RateLimit)
for _, name in SYSTEMS do
	local ok, err = pcall(function()
		Registry[name] = require(GameFolder[name])
		Registry[name].Init()
	end)
	table.insert(out.inits, { name = name, ok = ok, err = if ok then false else tostring(err) })
end
local remote = ReplicatedStorage.Remotes:FindFirstChild("Missions")
r.remote = remote ~= nil and remote:IsA("RemoteFunction")
local Rules, LootRules, Formulas = require(Shared.MissionRules), require(Shared.LootRules), require(Shared.Formulas)
local NatalRules, PR = require(Shared.NatalRules), require(Shared.PoliceRules)
local Missions, Carry, Shops, Loot, Economy, Treadmill, Museum, Police = Registry.Missions, Registry.Carry, Registry.Shops, Registry.Loot, Registry.Economy, Registry.Treadmill, Registry.Museum, Registry.Police
local M = Config.Missions

-- daqui em diante, gravadores no lugar dos remotes e o perfil é uma tabela daqui: nenhum save é tocado
local events = {}
local rec = { FireClient = function() end, FireAllClients = function() end }
local noop = { Connect = function() return { Disconnect = function() end } end }
Registry.Remotes = {
	Event = { FireClient = function(_, who, kind, data) table.insert(events, { who = who, kind = kind, data = data }) end },
	State = { FireClient = function(_, who, snapshot) who.state = snapshot end },
	Effect = rec, Alarm = rec, Notify = rec, NotifyPlayer = function() end, NotifyAll = function() end,
}
Registry.Data = { Get = function(p) return p.profile end }
local realPlots = Registry.Plots
Registry.Plots = setmetatable({
	Of = function(p) return p.plot or realPlots.Of(p) end, -- p.plot = {}: "chegou em casa" (o molde das outras conferências)
	IsInside = function(p, plot, strict) return p.plot ~= nil or realPlots.IsInside(p, plot, strict) end,
}, { __index = realPlots })

local nextId = -24500000
local function ghost(data) -- um jogador sem corpo: só o save
	nextId -= 1
	local attrs = {}
	return { Name = "MissoesCheck", DisplayName = "MissoesCheck", UserId = nextId, Parent = Players, CharacterRemoving = noop, attrs = attrs,
		profile = { Data = data, CanSave = true, Final = false }, GetAttribute = function(_, k) return attrs[k] end, SetAttribute = function(_, k, v) attrs[k] = v end,
		FindFirstChild = function() return nil end, FindFirstChildOfClass = function() return nil end, IsA = function() return false end }
end
local function grown() -- o save de quem já terminou o tutorial
	local data = defaultData()
	data.Tutorial = Config.Tutorial.Steps + 1
	data.Stats.Delivered = 1
	data.Treadmill.Level = 80 -- corre o que qualquer lugar pede (SpeedGate)
	return data
end
local function fake(at)
	local p = ghost(grown())
	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = "MissoesCheck", Workspace
	rig.HumanoidRootPart.Anchored = true
	rig:PivotTo(CFrame.new(at))
	p.Character = rig
	return p
end
local function give(p, ...) -- a lista de hoje com as missões que o teste quer: { tipo, meta, feito }
	local rows = {}
	for i, row in { ... } do rows[i] = { Kind = row[1], Goal = row[2], Have = row[3] or 0, Paid = false } end
	p.profile.Data.Missions = { Day = Rules.Day(M, os.time()), List = rows, Kit = false }
	return rows
end
local function told(who, kind)
	local list = {}
	for _, e in events do
		if e.who == who and e.kind == kind then table.insert(list, e.data) end
	end
	return list
end
local function waitFor(fn, secs) local t = os.clock() while not fn() and os.clock() - t < secs do task.wait(0.1) end return fn() end
local function deliver(p)
	p.plot = {}
	waitFor(function() return Carry.Get(p) == nil end, Config.Carry.CheckEvery * 6 + 2)
	p.plot = nil
end
local small = Workspace.SmallShops
local function inward(z) return if z > 0 then 1 else -1 end
local function atRegister(id) local at = small[id].Register.Position return Vector3.new(at.X, at.Y, at.Z - inward(at.Z) * 4) end
local function rob(p, id)
	p.Character:PivotTo(CFrame.new(atRegister(id)))
	Shops.Check.Began(Shops.Check.Stations[id], p)
	task.wait(Config.SmallShops[id].Hold + 0.05)
	Shops.Check.Triggered(Shops.Check.Stations[id], p)
	return Carry.Get(p) ~= nil
end
local function grab(p, id)
	for _, item in Loot.Check.Items do
		if item.shopId == id and item.rarity == "Comum" then
			p.Character:PivotTo(CFrame.new(item.host.Position + Vector3.new(0, 0, -inward(item.host.Position.Z) * 4)))
			Loot.Check.Began(item, p)
			task.wait(LootRules.Hold("Comum") + 0.05)
			Loot.Check.Triggered(item, p)
			return Carry.Get(p) ~= nil
		end
	end
	return false
end

local function part(name, fn)
	local ok, err = pcall(fn)
	if not ok then r["err" .. name] = tostring(err) end
end

-- 1) roubar e entregar pelo código do jogo: "Caixas" no caixa, "Vitrine" no item, "Dinheiro" na entrega e sem o bônus de quem tem
part("Roubo", function()
	local a = fake(atRegister("Padaria"))
	local rows = give(a, { "Caixas", 3 }, { "Vitrine", 1 }, { "Dinheiro", 100000 })
	Registry.Bonus.Add("conferencia", function(who, kind) return if who == a and kind == "Rob" then 2 else 1 end)
	local c = {}
	r.rob = c
	c.robbed = rob(a, "Padaria")
	c.register = rows[1].Have
	c.early = rows[3].Have
	local before = a.profile.Data.Wallet
	deliver(a)
	c.want, c.money, c.paid = Config.SmallShops.Padaria.Money, rows[3].Have, a.profile.Data.Wallet - before
	c.grabbed = grab(a, "Sorveteria")
	c.registerStill = rows[1].Have
	c.showEarly = rows[2].Have
	deliver(a)
	c.show = rows[2].Have
	c.want2, c.money2 = c.want + LootRules.Value(Config.SmallShops.Sorveteria.Money, "Comum"), rows[3].Have
	local done = told(a, "MissionDone")
	c.done = #done == 1 and done[1].Kind == "Vitrine" and done[1].Goal == 1 and done[1].Money == Rules.Money(M.PaySeconds, Formulas.FarmIncome(1))
	-- o que saiu da base de outro jogador não conta
	c.stole = Carry.Give(a, { Kind = "invasion", Amount = 500, VictimId = -1 })
	deliver(a)
	c.money3, c.paid3 = rows[3].Have, a.profile.Data.Wallet
	Registry.Bonus.Add("conferencia", function() return 1 end)
	a.Character:Destroy()
end)

-- 2) o Museu do Sol também é caixa
part("Museu", function()
	local pedestal = Workspace.BigHeists.MuseuSol.Register
	local b = fake(pedestal.Position + Vector3.new(0, 0, 5))
	local rows = give(b, { "Caixas", 1 }, { "Vitrine", 2 })
	local function step() local list = told(b, "MuseumStep") return list[#list] end
	Museum.Begin(b)
	for _ = 1, 4 do
		local s = step()
		Museum.Answer(b, s.step, s.key)
	end
	local done = told(b, "MissionDone")
	r.museum = { have = rows[1].Have, show = rows[2].Have, bag = Carry.Get(b) ~= nil, done = #done, icon = done[1] and done[1].Icon }
	Museum.OnPlayerRemoving(b)
	b.Character:Destroy()
end)

-- 3) a esteira e a compra na base, num terreno de verdade
part("Base", function()
	local c = fake(Vector3.new(0, 10, 0))
	local rows = give(c, { "Esteira", 5 }, { "Melhorar", 2 }, { "Fuga", 1 })
	local row = {}
	r.base = row
	row.plot = realPlots.Assign(c)
	Economy.OnLoaded(c)
	local belt = realPlots.Of(c).Built.Treadmill.Belt
	local rig = c.Character
	local legs = rig.Humanoid.HipHeight + rig.HumanoidRootPart.Size.Y / 2
	rig:PivotTo(CFrame.new(belt.Position + Vector3.new(0, belt.Size.Y / 2 + legs, 0)))
	Treadmill.Step(c, 1)
	row.still = rows[1].Have -- parado em cima da lona
	Treadmill.OnRun(c, true)
	for _ = 1, 3 do Treadmill.Step(c, 1) end
	Treadmill.Step(c, 0.5) Treadmill.Step(c, 0.25)
	row.run = rows[1].Have
	Treadmill.Step(c, 0.25)
	row.run2 = rows[1].Have
	rig:PivotTo(rig:GetPivot() + Vector3.new(0, 30, 0))
	Treadmill.Step(c, 1)
	row.off = rows[1].Have -- fora da lona
	rig:PivotTo(rig:GetPivot() - Vector3.new(0, 30, 0))
	Treadmill.Step(c, 1) Treadmill.Step(c, 1)
	row.full = rows[1].Have -- passou da meta: para nela
	c.profile.Data.Wallet = 1e6
	do -- a esteira e a placa de melhorar o treino ficam do lado de fora do muro: do portão até elas a base vende; longe dali, não
		local onBelt, plot = rig:GetPivot(), realPlots.Of(c)
		local gate, sign = plot.Anchors.Gate.WorldPosition, Config.FX.Treadmill.Sign
		local up, out = Vector3.new(0, legs, 0), ((gate - plot.Anchors.House.WorldPosition) * Vector3.new(1, 0, 1)).Unit
		local spots = { -- o passo para fora do portão, no meio do caminho, na frente da placa, na lona, e a praça lá longe
			gate + out * 3, gate:Lerp(belt.Position, 0.5), (belt.CFrame * CFrame.new(sign.X - 0.4, 0, sign.Z - 5)).Position,
			belt.Position + Vector3.new(0, belt.Size.Y / 2, 0), belt.Position + belt.CFrame.ZVector * (Config.PlotLook.Treadmill.Near.Radius + 6),
		}
		row.near, row.inside = {}, {}
		for i, spot in spots do
			rig:PivotTo(CFrame.new(spot + up))
			row.near[i], row.inside[i] = realPlots.NearTreadmill(c, plot), realPlots.IsInside(c, plot)
		end
		row.street = { Economy.Check.Buy(c, "Level") } -- da praça
		rig:PivotTo(onBelt)
	end
	c.profile.Data.Wallet = 0
	row.poor = { Economy.Check.Buy(c, "Level") }
	row.poorHave = rows[2].Have
	c.profile.Data.Wallet = 1e6
	row.bought = { Economy.Check.Buy(c, "Level") }
	row.up = rows[2].Have
	row.fence = c.profile.Data.Farm - 1 -- um nível da base: quantos subiu
	row.look = { Economy.Check.Buy(c, "MintLook", "0") } -- "0": o visual do nível dela
	row.upLook = rows[2].Have
	local state = Economy.Snapshot(c)
	row.state = state.Missions ~= nil and #state.Missions.List == 3 and state.Missions.List[1].Have == 5 and state.Missions.List[1].Paid == false and state.Missions.Kit == "wait"
		and state.Missions.Left > 0 and state.Missions.Left <= 86400
	row.json = pcall(HttpService.JSONEncode, HttpService, state)
	waitFor(function() return c.state ~= nil and c.state.Missions ~= nil and c.state.Missions.List[2].Have == 1 end, 2)
	row.pushed = c.state ~= nil and c.state.Missions ~= nil and c.state.Missions.List[2].Have == 1
	row.cardToday = (state.Card ~= nil) == not NatalRules.Active(Config.Natal, os.time()) -- com o Natal no ar, só o presente do Ladrão Noel
	realPlots.Release(c)
	c.Character:Destroy()
end)

-- 4) os prêmios: dois pedidos juntos, o kit, a mochila cheia, os pedidos tortos
part("Premio", function()
	local d = ghost(grown())
	d.profile.Data.Farm = 5
	local income = Formulas.FarmIncome(5)
	local money = Rules.Money(M.PaySeconds, income)
	give(d, { "Caixas", 3, 3 }, { "Fuga", 1, 1 }, { "Esteira", 60, 59 })
	local data = d.profile.Data
	local function wallet() return data.Wallet end
	local row = { money = money }
	r.prize = row
	local got = {}
	local before = wallet()
	for i = 1, 2 do task.spawn(function() got[i] = { Missions.Take(d, 1) } end) end
	row.twice = { got[1][1], got[2][1] }
	row.once = wallet() - before
	row.items = got[1][2] and got[1][2].items
	row.unready = { (Missions.Take(d, 3)) } -- falta um segundo de esteira
	row.kitEarly = (Missions.Take(d, "Kit"))
	task.wait(1.1) -- o limite de pedidos por segundo enche de novo
	Missions.Run(d, 1)
	local smoke, banana = data.Escape.Smoke, data.Escape.Banana
	row.kit = { (Missions.Take(d, "Kit")), (Missions.Take(d, "Kit")) }
	row.tools = { data.Escape.Smoke - smoke, data.Escape.Banana - banana }
	before = wallet()
	row.rest = { (Missions.Take(d, 2)), (Missions.Take(d, 3)) }
	row.restMoney = wallet() - before
	task.wait(1.1)
	before = wallet()
	row.junk = 0
	for i, junk in { 0, 4, 1.5, -1, "1", "kit", {}, true, 0 / 0, math.huge } do
		if Missions.Take(d, junk) then row.junk += 1 end
		if i % 3 == 0 then task.wait(1.1) end
	end
	if Missions.Take(d, nil) then row.junk += 1 end
	row.junkMoney = wallet() - before
	local state = Missions.State(d)
	row.paid = state.Kit == "paid" and state.List[1].Paid and state.List[2].Paid and state.List[3].Paid
	-- a mochila cheia: a ferramenta que não cabe vale no máximo 30 s da renda
	local e = ghost(grown())
	e.profile.Data.Farm = 5
	e.profile.Data.Escape = { Smoke = Config.Escape.Smoke.Max, Banana = Config.Escape.Banana.Max, Skate = false }
	give(e, { "Caixas", 3, 3 }, { "Fuga", 1, 1 }, { "Esteira", 60, 60 })
	before = e.profile.Data.Wallet
	row.fullOk = (Missions.Take(e, "Kit"))
	row.full, row.fullMost = e.profile.Data.Wallet - before, 2 * Rules.Money(M.FullSeconds, income)
	row.fullTools = e.profile.Data.Escape.Smoke == Config.Escape.Smoke.Max and e.profile.Data.Escape.Banana == Config.Escape.Banana.Max
	-- o limite: vinte pedidos de uma vez, todos por um prêmio pronto que não existe mais
	local f = ghost(grown())
	give(f, { "Caixas", 3, 3 }, { "Fuga", 1, 1 }, { "Esteira", 60, 60 })
	for _ = 1, 20 do Missions.Take(f, 9) end
	row.flood = (Missions.Take(f, 1)) == false
	task.wait(0.6)
	row.afterFlood = (Missions.Take(f, 1))
end)

-- 5) quem não pode receber: perfil só leitura, saindo, sem perfil, tutorial aberto. E o save antigo, sem os campos
part("Recusas", function()
	r.refuse = {}
	for name, change in {
		leitura = function(p) p.profile.CanSave = false end,
		saindo = function(p) p.profile.Final = true end,
		tutorial = function(p) p.profile.Data.Tutorial = Config.Tutorial.Steps end,
	} do
		local p = ghost(grown())
		give(p, { "Caixas", 3, 3 }, { "Fuga", 1, 1 }, { "Esteira", 60, 60 })
		p.profile.Data.Card = nil
		local before = p.profile.Data.Wallet
		change(p)
		local a, b, c = Missions.Take(p, 1), Missions.Take(p, "Kit"), Missions.Take(p, "Card")
		Missions.Count(p, "Fuga", 1)
		r.refuse[name] = not a and not b and not c and p.profile.Data.Wallet == before and p.profile.Data.Missions.List[1].Paid == false and p.profile.Data.Missions.Kit == false
			and Missions.State(p) == nil and Missions.Card(p) == nil
	end
	local lost = ghost(grown())
	lost.profile = nil
	Missions.OnLoaded(lost)
	Missions.Count(lost, "Caixas", 1)
	r.refuse.perfil = Missions.Take(lost, 1) == false and Missions.State(lost) == nil
	local old = ghost(grown())
	for _, key in { "Missions", "Card", "Escape" } do old.profile.Data[key] = nil end
	Missions.OnLoaded(old)
	local state = Missions.State(old)
	r.old = state ~= nil and #state.List == M.PerDay and state.Kit == "wait" and pcall(Missions.Card, old)
	local names = {}
	for _, m in if state then state.List else {} do table.insert(names, m.Kind) end
	r.oldList = table.concat(names, ", ")
	r.oldFuga = table.find(names, "Fuga") == nil -- quem ainda está na zona 1 não recebe a da polícia
end)

-- 6) o relógio de mentira: a meia-noite e o 7 de janeiro, com as datas de verdade do Config
part("Datas", function()
	local now = Config.Natal.Until - 86400 - 60 -- 5 de janeiro, 23h59 de Brasília
	local sent = {}
	local p = ghost(grown())
	local system = Missions.Make({
		Now = function() return now end, Clock = os.clock, Profile = function(who) return who.profile end, Body = function() return p end, Allow = function() return true end,
		Send = function(_, kind, data) table.insert(sent, { kind = kind, items = data.items }) end, Push = function() end, Earned = function() end, Log = function() end,
	})
	local data = p.profile.Data
	local money = Rules.Money(M.PaySeconds, Formulas.FarmIncome(1))
	local c = { money = money }
	r.dates = c
	system.OnLoaded(p)
	local first = data.Missions.Day
	for i = 1, 2 do data.Missions.List[i].Have = data.Missions.List[i].Goal end
	system.Take(p, 1)
	local before = data.Wallet
	now += 120 -- virou o dia com o dedo no botão: o segundo prêmio entra uma vez, e o pedido já é o da lista nova
	c.turned = { (system.Take(p, 2)), (system.Take(p, 2)) }
	c.late = data.Wallet - before
	c.fresh = data.Missions.Day == first + 1 and data.Missions.List[2].Have == 0 and data.Missions.List[2].Paid == false
	system.Tick({ p }) system.Tick({ p })
	c.sent = #sent == 1 and sent[1].kind == "MissionLate" and sent[1].items[1].kind == "Money" and sent[1].items[1].amount == money
	c.once = data.Wallet - before
	-- 6 de janeiro, 23h59min59: ainda é Natal. Um segundo depois, o cartão abre
	now = Config.Natal.Until - 1
	c.before = system.Card(p) == nil and (system.Take(p, "Card")) == false and data.Card.Stamp == 0
	now = Config.Natal.Until
	local card = system.Card(p)
	c.after = card ~= nil and card.Stamp == 0
	c.clock = os.date("!%d/%m %H:%M", now - 3 * 3600)
	local stamps, seen = {}, {}
	for day = 0, 8 do
		now = Config.Natal.Until + (if day >= 4 then day + 3 else day) * 86400 + 60 -- faltou três dias no meio: o cartão espera
		local ok, got = system.Take(p, "Card")
		local again = system.Take(p, "Card")
		now += 86400 - 120
		local later = system.Take(p, "Card") -- 23h59 do mesmo dia
		table.insert(stamps, if ok and not again and not later then got.stamp else "?")
		if ok and got.stamp <= 7 and not seen[got.stamp] then
			seen[got.stamp] = HttpService:JSONEncode(got.items)
		end
	end
	c.stamps = table.concat(stamps, " ")
	c.gifts = seen
	c.rare = data.Decoders.Raro
end)

-- 7) despistar a polícia de verdade: caiu, não conta; escapou, conta uma vez
part("Fuga", function()
	local officer
	waitFor(function()
		for _, m in if Workspace:FindFirstChild("Police") then Workspace.Police:GetChildren() else {} do
			if m:GetAttribute("IsPolice") == true and m:GetAttribute("Zone") == 3 then officer = m end
		end
		return officer ~= nil
	end, 20)
	local at, spot = officer.HumanoidRootPart.Position, nil
	for _, d in { Vector3.new(30, 0, 0), Vector3.new(-30, 0, 0), Vector3.new(0, 0, 30), Vector3.new(0, 0, -30) } do
		local x = at + d
		if PR.ZoneAt(x.X, x.Z) == 3 and not PR.Safe(x.X, x.Z) then spot = spot or x end
	end
	local q = fake(spot)
	q.attrs.Tutorial = Config.Tutorial.Steps + 1 -- sem isto a polícia o toma por alguém no tutorial
	q.Character:SetAttribute("Stamina", 1e6)
	local rows = give(q, { "Fuga", 1 })
	local c = {}
	r.escape = c
	Police.Source = function() return { q } end
	local function chase()
		Carry.Give(q, { Kind = "shop", Amount = 300, ShopId = "Pastelaria" })
		local seen = waitFor(function() return q.attrs.Chased == true end, 8)
		task.wait(M.Escape.Chase + 1)
		return seen and q.attrs.Chased == true
	end
	c.chased = chase()
	q.Character:SetAttribute("Knocked", true) -- caiu com a polícia atrás
	task.wait(M.Escape.Clear + 1.5)
	c.fell = rows[1].Have
	q.Character:SetAttribute("Knocked", nil)
	c.again = chase()
	c.during = rows[1].Have
	q.Character:PivotTo(CFrame.new(0, spot.Y, 0)) -- a praça: ali ela não entra
	local t0 = os.clock()
	waitFor(function() return rows[1].Have == 1 end, 25)
	c.took = os.clock() - t0
	task.wait(1)
	c.have, c.done = rows[1].Have, #told(q, "MissionDone")
	Police.Source = nil
	q.Character:Destroy()
end)
return HttpService:JSONEncode(out)
"""


def check_servidor(result):
    lines, row = rows("servidor")
    r = result["r"]
    broken = [f"{i['name']}: {i['err']}" for i in result["inits"] if not i["ok"]]
    row(not broken and r.get("remote") is True, f"os {len(result['inits'])} sistemas ligam e o remoto Missions existe {broken or ''}")
    errors = [f"{k[3:]}: {v}" for k, v in r.items() if k.startswith("err")]
    row(not errors, f"as sete cenas correram inteiras {errors or ''}")
    c = r.get("rob") or {}
    row(c.get("robbed") and c.get("register") == 1 and c.get("early") == 0 and c.get("registerStill") == 1, f"o caixa roubado conta na hora, e o item da vitrine não é caixa ({c.get('register')}, {c.get('registerStill')})")
    row(c.get("grabbed") and c.get("showEarly") == 0 and c.get("show") == 1 and c.get("done") is True, "o item da vitrine conta quando chega na base, e a missão avisa que ficou pronta uma vez")
    row(c.get("money") == c.get("want") and c.get("paid") == 2 * (c.get("want") or 0) and c.get("money2") == c.get("want2"),
        f"\"Dinheiro\" conta o valor da loja, sem o bônus: contou {c.get('money')}, a carteira ganhou {c.get('paid')} com o 2x")
    row(c.get("stole") is True and c.get("money3") == c.get("money2"), f"o dinheiro tirado da base de outro jogador não conta ({c.get('money3')})")
    m = r.get("museum") or {}
    row(m.get("have") == 1 and m.get("show") == 0 and m.get("bag") is True and m.get("done") == 1 and m.get("icon"), f"o Museu do Sol também conta como caixa ({m})")
    b = r.get("base") or {}
    row(b.get("still") == 0 and b.get("run") == 3 and b.get("run2") == 4 and b.get("off") == 4 and b.get("full") == 5,
        f"a esteira conta só correndo na lona, soma as frações e para na meta ({[b.get(k) for k in ('still', 'run', 'run2', 'off', 'full')]})")
    row((b.get("poor") or [None])[0] is False and b.get("poorHave") == 0 and (b.get("bought") or [None])[0] is True and b.get("up") == 1 and b.get("fence") == 1,
        f"a melhoria comprada na base conta; sem dinheiro, nada ({b.get('poor')}, {b.get('bought')})")
    row(b.get("street") == [False, "GO_HOME"] and b.get("near") == [True, True, True, True, False] and b.get("inside") == [False] * 5,
        f"a base vende também do lado de fora do muro, do portão até a placa e a esteira; na praça lá longe, não ({b.get('street')}, {b.get('near')}, {b.get('inside')})")
    row((b.get("look") or [None])[0] is True and b.get("upLook") == 1, f"trocar só a cara da máquina não é melhoria ({b.get('look')})")
    row(b.get("state") is True and b.get("json") is True and b.get("pushed") is True, "a tela recebe as missões no State, com o progresso novo")
    row(b.get("cardToday") is True, "hoje: com o Natal no ar o cartão de carimbos não aparece")
    p = r.get("prize") or {}
    money = p.get("money")
    row(p.get("twice") == [True, False] and p.get("once") == money and p.get("items") == [{"kind": "Money", "amount": money}], f"dois pedidos juntos pagam uma vez só (${money})")
    row(p.get("unready") == [False] and p.get("kitEarly") is False, "missão por fazer e kit antes da hora: nada")
    row(p.get("kit") == [True, False] and p.get("tools") == [1, 1] and p.get("rest") == [True, True] and p.get("restMoney") == 2 * (money or 0) and p.get("paid") is True, f"o kit e as outras duas, uma vez cada ({p.get('tools')})")
    row(p.get("junk") == 0 and p.get("junkMoney") == 0, "pedido torto não paga nada")
    row(p.get("fullOk") is True and 0 < (p.get("full") or 0) <= (p.get("fullMost") or 0) and p.get("fullTools") is True, f"a ferramenta que não cabe paga no máximo 30 s da renda cada (${p.get('full')} de ${p.get('fullMost')})")
    row(p.get("flood") is True and p.get("afterFlood") is True, "vinte pedidos de uma vez esgotam o limite, e o prêmio continua lá")
    f = r.get("refuse") or {}
    row(all(f.get(k) is True for k in ("leitura", "saindo", "tutorial", "perfil")), f"perfil só leitura, saindo, tutorial aberto e sem perfil: nada é pago nem mostrado ({f})")
    row(r.get("old") is True and r.get("oldFuga") is True, f"save antigo, sem os campos: recebe as três do dia ({r.get('oldList')})")
    d = r.get("dates") or {}
    row(d.get("turned") == [False, False] and d.get("late") == d.get("money") and d.get("once") == d.get("money") and d.get("fresh") is True and d.get("sent") is True,
        f"a meia-noite com o dedo no botão: o prêmio de ontem entra uma vez, e o aviso sai uma vez (${d.get('late')})")
    row(d.get("before") is True and d.get("after") is True and d.get("clock") == "07/01 00:00", f"o cartão: 6 de janeiro às 23h59 não, {d.get('clock')} sim")
    row(d.get("stamps") == "1 2 3 4 5 6 7 1 2", f"um carimbo por dia, faltar não zera e depois do 7 vem o 1 ({d.get('stamps')})")
    gifts = d.get("gifts") or []
    row(len(gifts) == 7 and '"Decoder"' in gifts[6] and "Raro" in gifts[6] and d.get("rare") == 1, f"os sete prêmios do cartão ({gifts})")
    e = r.get("escape") or {}
    row(e.get("chased") is True and e.get("fell") == 0, f"a polícia persegue; quem cai não despistou ninguém ({e})")
    row(e.get("again") is True and e.get("during") == 0 and e.get("have") == 1 and e.get("done") == 1, f"quem escapa conta uma vez, {round(e.get('took') or 0, 1)} s depois de sumir na praça")
    logs = [x["text"][:200] for x in result["logs"] if x["kind"] == "MessageError" or "[Missions]" in x["text"]]
    row(not logs, f"o Output fica sem erro nem aviso das missões {logs[:4]}")
    return lines


def main():
    both = "--servidor" not in sys.argv and "--telas" not in sys.argv
    parts = []
    if both or "--servidor" in sys.argv:
        parts.append(("das missões (servidor)", build_servidor, check_servidor))
    if both or "--telas" in sys.argv:
        parts.append(("das missões (telas)", lambda: screens_check.build_script(TELAS), check_telas))
    bad = total = 0
    for name, build, judge in parts:
        script = build()
        if "--script" in sys.argv:
            print(script)
            continue
        one = game_check.run_one(name, script, "180s")
        if one is None:
            return 1
        if "--dump" in sys.argv and one.get("shots"):
            with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
                json.dump(one, f, ensure_ascii=False)
        for ok, text in judge(one):
            print(text)
            total += 1
            bad += not ok
    if "--script" not in sys.argv:
        print(f"\n{total - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
