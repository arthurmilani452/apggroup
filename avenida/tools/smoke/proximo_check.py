#!/usr/bin/env python3
"""
Confere a linha do PRÓXIMO PRÊMIO (StarterPlayerScripts/NextPrize) num servidor do Roblox de verdade (Open Cloud).

    python3 avenida/tools/smoke/proximo_check.py                 # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/proximo_check.py --dump ui.json  # também grava a árvore das telas (a foto de estudo é desenhada dela)
    python3 avenida/tools/smoke/proximo_check.py --script        # só escreve o script

Os módulos são os de avenida/src e os dublês são os do screens_check: o jogador, as teclas e o RenderStepped. Cada tela tem a sua cópia dos módulos.
Aqui a linha segura o prêmio por menos tempo (HOLD), para a conferência caber em um minuto; os 12 s de verdade são do next_spec.
Não exercitado: o dedo na linha, o desenho numa tela de verdade e uma pessoa jogando.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import screens_check  # noqa: E402

BODY = r"""
local ok, err = pcall(function()
	Locale.Set("pt")
	local Rules = require(Shared.NextRules)
	local MalaRules = require(Shared.MalaRules)
	local TrophyRules = require(Shared.TrophyRules)
	local N, U = Config.NextPrize, Config.UI.NextPrize
	N.Hold, N.Stay = 1.2, 2.4
	local input = _G.Tela.UserInputService
	local C: any, made = nil, 0
	player.CharacterAdded = signal()

	-- o terreno: o cofre dentro da casa, a porta, a bancada das malas
	local function part(name, at, parent)
		local p = Instance.new("Part")
		p.Name, p.Anchored, p.Size, p.CFrame, p.Parent = name, true, Vector3.one, CFrame.new(at), parent
		return p
	end
	local function folder(name, parent)
		local f = Instance.new("Folder")
		f.Name, f.Parent = name, parent
		return f
	end
	local anchors, built = folder("Anchors", plot), folder("Built", plot)
	part("Spawn", Vector3.new(0, 1, 20), anchors) part("Door", Vector3.new(0, 1, 5), anchors) part("Vault", Vector3.new(10, 1, 0), anchors)
	local vault = part("Vault", Vector3.new(10, 201, 0), built)
	local estante = folder("Shelf", built)
	part("Anchor", Vector3.new(-20, 201, -10), estante)
	local old = Workspace:FindFirstChild("Homes")
	if old then old.Parent = nil end
	local homes = folder("Homes", Workspace)
	local home = folder("Home1", homes)
	part("Exit", Vector3.new(0, 201, 12), home)
	local bench = part("MalaPoint", Vector3.new(-14, 201, 0), home)
	local HOME, INSIDE, STREET = CFrame.new(0, 5, 20), CFrame.new(0, 201, 5), CFrame.new(300, 5, 0)

	local function start(over) -- o State de quem acabou o tutorial
		local s = snapshot({ Wallet = 120, Vault = 0, VaultCap = 1200, Income = 4, House = 1, Fence = 0, Farm = 2, Treadmill = { Tier = 1, Level = 0, Bar = 0 }, Stamina = 0, Parts = 0, Decoders = {}, Pistons = {},
			Weapons = { Soco = 1, Chinelo = 1 }, Escape = { Smoke = 0, Banana = 0, Skate = false }, Security = 1, Trophies = TrophyRules.Encode({ Broa = 1 }), Tutorial = Config.Tutorial.Steps + 1, Delivered = 5 })
		for k, v in over or {} do s[k] = v end
		return s
	end
	local function world(w, h, touch)
		if C then C.gui:Destroy() C.M:Destroy() end
		playerGui:ClearAllChildren()
		view = Vector2.new(w, h)
		local mine = table.clone(input)
		mine.TouchEnabled, mine.KeyboardEnabled, mine.MouseEnabled = touch, not touch, not touch
		mine.PreferredInput = if touch then Enum.PreferredInput.Touch else Enum.PreferredInput.KeyboardAndMouse
		_G.Tela.UserInputService = mine
		made += 1
		local M = makeFolder(ReplicatedStorage, "Tela" .. made, CLIENT_SOURCES)
		local kit = require(M.UIKit)
		kit.viewport = function() return view end
		local plain = kit.button
		kit.button = function(props, text, fn)
			local b, t = plain(props, text, fn)
			press[b] = fn
			return b, t
		end
		require(M.Skin).Enable()
		require(M.PanelKit).Init(playerGui, function(text) table.insert(toasts, text) end)
		local gui = Instance.new("ScreenGui")
		gui.Name, gui.Parent = "AvenidaHud", playerGui
		local Hud = require(M.Hud)
		Hud.Mount(gui)
		require(M.WeaponBar).Start(gui)
		require(M.AttackInput).Start(gui)
		require(M.RouteGuide).Start(function() end)
		require(M.RouteGuide).SetTop(Hud.CenterTop())
		C = { M = M, gui = gui, Hud = Hud, Route = require(M.RouteGuide), Kit = kit, Next = require(M.NextPrize), Panel = require(M.PanelKit), opened = {} }
		return C
	end
	local function state(s) -- como o ClientMain: o State chega a todos
		C.state = s
		C.Route.Update(s) C.Hud.Update(s) C.Next.Update(s)
		require(C.M.PhonePanel).Update(s)
	end
	local function wake()
		C.Next.Start({ Open = function(which) table.insert(C.opened, which) end })
	end
	local function line() return C.gui.Stats:FindFirstChild("NextPrize") end
	local function say() local l = line() return if l and l.Visible then l.Flap.Face.Text.Text else nil end
	local function speed() return C.gui.Stats.Visible and C.gui.Stats.Speed.Visible and C.gui.Stats.Wallet.Visible end -- a velocidade e o dinheiro: nunca saem
	-- onde uma peça fica na tela, em pixels, e a escala dela (aqui ninguém desenha: é a conta do Roblox, com o UIScale de cada um)
	local function place(o)
		if not o:IsA("GuiObject") then return { 0, 0, view.X, view.Y }, 1 end
		local at, k = place(o.Parent)
		local own = o:FindFirstChildOfClass("UIScale")
		local mul, w, h = if own then own.Scale else 1, at[3] - at[1], at[4] - at[2]
		local sx, sy = (o.Size.X.Scale * w + o.Size.X.Offset * k) * mul, (o.Size.Y.Scale * h + o.Size.Y.Offset * k) * mul
		local x = at[1] + o.Position.X.Scale * w + o.Position.X.Offset * k - o.AnchorPoint.X * sx
		local y = at[2] + o.Position.Y.Scale * h + o.Position.Y.Offset * k - o.AnchorPoint.Y * sy
		return { x, y, x + sx, y + sy }, k * mul
	end
	-- a linha contra os botões da esquerda (com o "!" vermelho), a velocidade e o dinheiro: a folga em px e o que encostou
	local function room(name)
		local face, low, hits = line().Flap.Face, 0, {}
		local mine = { icone = place(face.Icon), texto = place(face.Text), barra = place(face.Bar), bolinha = place(face.Go), toque = place(line().Tap) }
		local others = { velocidade = place(C.gui.Stats.Speed), dinheiro = place(C.gui.Stats.Wallet) }
		for _, b in C.gui.Left:GetChildren() do
			if b:IsA("GuiObject") and b.Visible then
				others[b.Name] = place(b)
				low = math.max(low, others[b.Name][4])
				local mark = b:FindFirstChild("Badge", true)
				if mark then others[b.Name .. "!"] = place(mark) end
			end
		end
		for what, a in mine do
			for who, b in others do
				if not (what == "toque" and who == "velocidade") and a[1] < b[3] - 0.5 and b[1] < a[3] - 0.5 and a[2] < b[4] - 0.5 and b[2] < a[4] - 0.5 then table.insert(hits, what .. " em " .. who) end
			end
		end
		table.insert(r.room, { name, math.floor((mine.icone[2] - low) * 10 + 0.5) / 10, math.floor((others.velocidade[2] - mine.barra[4]) * 10 + 0.5) / 10, math.floor(mine.toque[4] - mine.toque[2]), hits, speed() })
	end
	r.room = {}
	local function fill() local f = line().Flap.Face.Bar.Room.Fill return if f.Visible then f.Size.X.Scale else 0 end
	local function malas(list)
		local s = MalaRules.Clean({ List = list })
		plot:SetAttribute("Malas", MalaRules.Encode(s))
	end
	plot:SetAttribute("Owner", player.UserId)
	local now = function() return Workspace:GetServerTimeNow() end
	local function missions(list) return { Left = 5 * 3600, Kit = "wait", List = list } end
	local function mission(kind, goal, have) return { Kind = kind, Goal = goal, Have = have, Paid = false, Money = 480 } end
	local function all_(name) -- o HUD, o canto e a rota, na ordem em que o Roblox desenha
		local list = {}
		for _, g in playerGui:GetChildren() do if g:IsA("ScreenGui") and g.Enabled then table.insert(list, g) end end
		table.sort(list, function(a, b) return a.DisplayOrder < b.DisplayOrder end)
		local tree = { class = "Folder", name = name, children = {} }
		for _, g in list do for _, child in round(dump(g)).children or {} do table.insert(tree.children, child) end end
		out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = tree }
	end
	body:SetAttribute("BaseWalkSpeed", 20)
	body:SetAttribute("MaxStamina", 100) body:SetAttribute("Stamina", 100)
	root.CFrame = STREET

	---------------------------------------------------------------------
	-- 1) quando ela aparece, e o que diz
	---------------------------------------------------------------------
	_G.Tela.At = "a parte 1"
	world(812, 375, true)
	player:SetAttribute("Tutorial", 5)
	wake()
	task.wait(0.4)
	r.quiet = line() ~= nil and not line().Visible and speed() -- sem State
	state(start({ Tutorial = 5 }))
	task.wait(0.4)
	r.lesson = not line().Visible and speed() -- no tutorial
	player:SetAttribute("Tutorial", 6)
	state(start({ Wallet = 200 }))
	task.wait(0.8)
	r.first = { say(), speed(), math.floor(fill() * 100 + 0.5), line().Tap.Visible, line().Flap.Face.Go.Visible, line().Flap.Face.Icon.Image == AssetIds.farm }
	state(start({ Wallet = 380 }))
	task.wait(1.2)
	r.grew = { say(), math.floor(fill() * 100 + 0.5) }

	-- 2) some quando a pessoa está ocupada; a velocidade nunca sai
	_G.Tela.At = "a parte 2"
	r.hides = {}
	for _, case in { { body, "Carrying", 300 }, { player, "Chased", true }, { player, "Racing", true }, { player, "HandsBusy", true }, { body, "Knocked", true }, { body, "Hidden", true }, { player, "Tutorial", 3, 6 } } do
		case[1]:SetAttribute(case[2], case[3])
		task.wait(0.3)
		local gone = not line().Visible and speed()
		case[1]:SetAttribute(case[2], case[4])
		task.wait(0.35)
		table.insert(r.hides, { case[2], gone, line().Visible and speed() })
	end
	local cinema = Instance.new("ScreenGui")
	cinema.Name, cinema.Parent = "AvenidaCinema", playerGui
	task.wait(0.3)
	local gone = not line().Visible
	cinema:Destroy()
	task.wait(0.35)
	table.insert(r.hides, { "cena", gone, line().Visible })
	require(C.M.PhonePanel).Show("Missions")
	task.wait(0.3)
	gone = not line().Visible
	C.Panel.CloseCurrent()
	task.wait(M.CloseTime + 0.5)
	table.insert(r.hides, { "painel", gone, line().Visible })
	local shop = Instance.new("ScreenGui") -- o cartão de oferta da loja, do lado
	shop.Name, shop.Parent = "AvenidaOffer", playerGui
	Instance.new("Frame", shop).Name = "Offer"
	task.wait(0.3)
	gone = not line().Visible and speed()
	shop.Offer:Destroy()
	task.wait(0.35)
	table.insert(r.hides, { "oferta", gone, line().Visible })
	-- as três linhas juntas: a velocidade muda e o turbo comprado entra com o prêmio na tela
	local slow = C.gui.Stats.Speed.Value.Text
	body:SetAttribute("BaseWalkSpeed", 21)
	player:SetAttribute("TurboLeft", 500)
	task.wait(0.5)
	r.speed = { line().Visible and speed(), slow, C.gui.Stats.Speed.Value.Text, C.gui.Stats.Speed.Turbo.Visible }
	player:SetAttribute("TurboLeft", nil)

	---------------------------------------------------------------------
	-- 3) a troca: segura, e vira a plaquinha
	---------------------------------------------------------------------
	_G.Tela.At = "a parte 3"
	state(start({ Wallet = 200 })) -- faltam uns 40 s de jogo para a máquina: a mala abre antes
	malas({ { Slot = 1, Kind = "Comum", Ready = now() + 21 } })
	local t0, low, seen = os.clock(), 1e9, {}
	while os.clock() - t0 < 2.6 do
		low = math.min(low, line().Flap.Size.Y.Scale)
		local text = say()
		if text and seen[#seen] ~= text then table.insert(seen, text) end
		task.wait()
	end
	r.flip = { low, line().Flap.Size.Y.Scale, line().Flap.ClipsDescendants }
	r.mala = { say(), string.match(say() or "", "^MALA ABRE EM 0:%d%d$") ~= nil, seen[1] }
	C.Next.Delivered({ amount = 60, mala = { Slot = 1, Kind = "Comum", Ready = MalaRules.Next(MalaRules.Decode(plot:GetAttribute("Malas"))).Ready, Time = 40 } })
	task.wait(1.1)
	r.malaBar = math.abs(fill() - (40 - (MalaRules.Next(MalaRules.Decode(plot:GetAttribute("Malas"))).Ready - now())) / 40) < 0.06
	-- abriu: PRONTO!, a bolinha, e o toque leva para casa e, lá dentro, até a bancada
	malas({ { Slot = 1, Kind = "Comum", Ready = now() - 3 } })
	task.wait(1.3)
	local full = os.clock()
	while fill() < 0.995 and os.clock() - full < 2 do task.wait() end -- a barra ainda anda um pouco: o servidor de teste às vezes está devagar
	r.ready = { say(), line().Tap.Visible and line().Flap.Face.Go.Visible, math.floor(fill() * 100 + 0.5) }
	press[line().Tap]()
	r.goes = { C.Route.Marked() }
	root.CFrame = HOME
	step:Fire(1 / 60)
	local fx = Workspace:FindFirstChild("AvenidaNextFX")
	table.insert(r.goes, C.Route.Marked() == nil and fx ~= nil and fx.Pin.Enabled and fx.Pin.Adornee.Parent.Name) -- no terreno: a porta
	player:SetAttribute("HomeIn", 1)
	root.CFrame = INSIDE
	step:Fire(1 / 60)
	table.insert(r.goes, fx.Pin.Enabled and fx.Pin.Adornee.Parent.Name) -- dentro: a bancada
	root.CFrame = bench.CFrame
	step:Fire(1 / 60)
	table.insert(r.goes, Workspace:FindFirstChild("AvenidaNextFX") == nil and step:Count())
	player:SetAttribute("HomeIn", nil)
	-- ninguém foi buscar: dá a vez, e não some
	task.wait(3)
	r.turn = say()
	malas({})
	root.CFrame = STREET

	---------------------------------------------------------------------
	-- 4) o toque de cada prêmio
	---------------------------------------------------------------------
	_G.Tela.At = "a parte 4"
	N.Stay = 30
	state(start({ Wallet = 100, Vault = 450 }))
	task.wait(1.8)
	r.vault = { say(), line().Tap.Visible }
	press[line().Tap]()
	table.insert(r.vault, C.Route.Marked())
	N.Stay, N.Rest = 0.5, 3
	task.wait(2.2)
	r.going = { say() } -- ela está indo: o prêmio não sai da linha, por mais que demore
	C.Route.Mark(nil)
	step:Fire(1 / 60)
	table.insert(r.vault, Workspace:FindFirstChild("AvenidaNextFX") == nil) -- tirou a rota: as setas também saem
	task.wait(2)
	table.insert(r.going, say()) -- desistiu: dá a vez
	N.Stay = 30
	state(start({ Wallet = 560 }))
	task.wait(3.6) -- o respiro dela acaba
	r.buy = { say() }
	press[line().Tap]()
	table.insert(r.buy, C.Route.Marked())
	root.CFrame = HOME
	press[line().Tap]()
	table.insert(r.buy, C.opened[1])
	root.CFrame = STREET
	C.Route.Mark(nil)
	state(start({ Wallet = 40, Missions = missions({ mission("Caixas", 3, 3), mission("Vitrine", 2, 0), mission("Esteira", 60, 0) }) }))
	task.wait(1.8)
	r.mission = { say() }
	press[line().Tap]()
	task.wait(0.2)
	local tabs = playerGui.AvenidaPanels:FindFirstChild("PhoneScrim", true) or playerGui.AvenidaPanels:FindFirstChildWhichIsA("TextButton")
	table.insert(r.mission, tabs ~= nil and not line().Visible)
	C.Panel.CloseCurrent()
	task.wait(M.CloseTime + 0.4)
	-- a prateleira: falta um item; a entrega que a fecha enche a barra, e o toque leva à estante
	local most, last = {}, nil
	for _, trophy in TrophyRules.Zone(1) do most[trophy.Item] = 1 last = trophy.Item end
	most[last] = nil
	state(start({ Wallet = 0, Trophies = TrophyRules.Encode(most) }))
	task.wait(1.8)
	r.shelf = { say() }
	most[last] = 1
	state(start({ Wallet = 0, Trophies = TrophyRules.Encode(most) }))
	task.wait(1.2)
	table.insert(r.shelf, say())
	table.insert(r.shelf, math.floor(fill() * 100 + 0.5))
	press[line().Tap]()
	table.insert(r.shelf, C.Route.Marked())
	root.CFrame = HOME
	step:Fire(1 / 60)
	player:SetAttribute("HomeIn", 1)
	root.CFrame = INSIDE
	step:Fire(1 / 60)
	fx = Workspace:FindFirstChild("AvenidaNextFX")
	table.insert(r.shelf, fx ~= nil and fx.Pin.Enabled and fx.Pin.Adornee.Parent.Parent.Name)
	root.CFrame = CFrame.new(-20, 201, -10)
	step:Fire(1 / 60)
	table.insert(r.shelf, Workspace:FindFirstChild("AvenidaNextFX") == nil)
	player:SetAttribute("HomeIn", nil)
	root.CFrame = STREET

	---------------------------------------------------------------------
	-- 5) um prêmio de outra parte do jogo, o que quebra e "menos movimento"
	---------------------------------------------------------------------
	_G.Tela.At = "a parte 5"
	local asked, touched = 0, 0
	C.Next.Source("Quebrada", function() asked += 1 error("de propósito") end)
	C.Next.Source("Porquinho", function(x)
		return { Id = "Porquinho", Icon = "cofre", Color = "Pink", Key = "NEXT_OTHER", What = { "SHOP_Quiosque" }, Have = 9, Need = 10, Seconds = 0.5, Ready = true, Go = function() touched += x.Pace.Trip end }
	end)
	state(start({ Wallet = 40 }))
	task.wait(2)
	r.source = { say(), asked > 1 }
	press[line().Tap]()
	table.insert(r.source, touched > 0)
	C.Next.Source("Porquinho", nil) C.Next.Source("Quebrada", nil)
	player:SetAttribute("LessMotion", true)
	low = 1e9
	t0 = os.clock()
	while os.clock() - t0 < 1.6 do low = math.min(low, line().Flap.Size.Y.Scale) task.wait() end
	r.calm = { say(), low }
	player:SetAttribute("LessMotion", nil)
	-- nada de texto cortado: a letra cabe no lugar dela, em português e em inglês
	r.tight = {}
	r.english = nil
	Locale.Set("en")
	state(start({ Wallet = 200 }))
	task.wait(1.6)
	r.english = say()
	Locale.Set("pt")

	---------------------------------------------------------------------
	-- 6) o lugar dela, com o maior texto e pronta para tocar: não encosta nos botões, no "!", na velocidade nem no dinheiro
	---------------------------------------------------------------------
	_G.Tela.At = "o lugar"
	N.Hold, N.Stay = 0, 99
	for _, s in { { "812x375", 812, 375, true }, { "667x375", 667, 375, true }, { "640x360", 640, 360, true }, { "800x360", 800, 360, true }, { "390x844", 390, 844, true }, { "1180x820", 1180, 820, true }, { "1280x720", 1280, 720, false }, { "1366x657", 1366, 657, false } } do
		world(s[2], s[3], s[4])
		C.Next.Source("Longo", function()
			return { Id = "Longo", Icon = "vitrine", Color = "Pink", Key = "NEXT_DONE", What = { "NEXT_SHELF_2" }, Have = 8, Need = 8, Seconds = 0, Ready = true }
		end)
		state(start({ Wallet = 5000, Missions = missions({ mission("Caixas", 3, 3) }) }))
		wake()
		task.wait(1)
		if line().Visible then room(s[1]) else table.insert(r.room, { s[1], "sem a linha" }) end
		if s[1] == "390x844" then -- com o celular em pé, o nome da arma sobe para cima da linha
			r.ledge = { math.abs(C.Hud.Ledge() - place(line())[2]) < 1 }
			player:SetAttribute("HandsBusy", true)
			task.wait(0.4)
			table.insert(r.ledge, math.abs(C.Hud.Ledge() - place(C.gui.Stats)[2]) < 1)
			player:SetAttribute("HandsBusy", nil)
		end
	end
	world(568, 320, true) -- o celular mais baixinho: quem não aparece é ela
	state(start({ Wallet = 5000 }))
	wake()
	task.wait(0.8)
	r.low = { not line().Visible, speed() }

	---------------------------------------------------------------------
	-- 7) as fotos: cinco momentos de verdade, no celular e no computador, e o antes e depois da tela inteira
	---------------------------------------------------------------------
	_G.Tela.At = "as fotos"
	for _, tool in { "Chinelo" } do
		local one = Instance.new("Tool")
		one.Name = tool
		one:SetAttribute("WeaponId", tool)
		one.Parent = bag
	end
	local hands = Instance.new("Humanoid")
	hands.Parent = body
	r.fit = {}
	local day = { mission("Caixas", 3, 1), mission("Vitrine", 2, 0), mission("Esteira", 60, 0) }
	local close = { mission("Caixas", 3, 2), mission("Vitrine", 2, 1), mission("Esteira", 60, 0) }
	local shelf = {}
	for _, trophy in TrophyRules.Zone(1) do shelf[trophy.Item] = 1 end
	for i, trophy in TrophyRules.Zone(2) do if i > 2 then shelf[trophy.Item] = 1 end end
	local moments = {
		{ "1_mala", { Wallet = 340, Farm = 3, Income = 8, Missions = missions({ day[1], day[2] }) }, { { Slot = 1, Kind = "Comum", Ready = 80 } } },
		{ "2_maquina", { Wallet = 380, Missions = missions(day) }, {} },
		{ "3_missao", { Wallet = 1240, Farm = 5, Income = 30, House = 2, Weapons = { Soco = 1, Chinelo = 1, TacoMadeira = 1 }, Missions = missions(close) }, {} },
		{ "4_pronto", { Wallet = 2150, Farm = 4, Income = 15, Missions = missions(day) }, {} },
		{ "5_trofeu", { Wallet = 90, House = 3, Farm = 6, Income = 55, Treadmill = { Tier = 2, Level = 0, Bar = 0 }, Weapons = { Soco = 1, Chinelo = 1, TacoMadeira = 1 }, Trophies = TrophyRules.Encode(shelf) }, {} },
	}
	for _, s in { { "celular", 812, 375, true, "pt" }, { "pc", 1280, 720, false, "pt" }, { "empe", 390, 844, true, "pt" }, { "celular_en", 812, 375, true, "en" } } do
		world(s[2], s[3], s[4])
		Locale.Set(s[5])
		malas({})
		state(start(moments[1][2]))
		C.Route.Mark("Quiosque")
		task.wait(0.6)
		if s[5] == "pt" then all_(s[1] .. "_0_antes") end
		wake()
		for i, m in moments do
			local list = {}
			for _, one in m[3] do table.insert(list, { Slot = one.Slot, Kind = one.Kind, Ready = math.floor(now()) + one.Ready + 2 }) end
			malas(list)
			state(start(m[2]))
			C.Next.Delivered({ amount = 60, mala = if list[1] then { Slot = 1, Kind = list[1].Kind, Ready = MalaRules.Next(MalaRules.Decode(plot:GetAttribute("Malas"))).Ready, Time = 180 } else nil })
			task.wait(1.9)
			local label = line().Flap.Face.Text
			table.insert(r.fit, { s[1], m[1], say(), label.Size.X.Offset, measure(label).whole / 100 * label.Size.Y.Offset, label.Size.Y.Offset * C.Kit.currentScale(), speed() })
			if s[5] == "pt" or i <= 4 then all_(s[1] .. "_" .. m[1]) end
		end
	end
	Locale.Set("pt")
end)
r.err = if ok then false else tostring(err) .. " (em " .. tostring(_G.Tela.At) .. ")"
playerGui:Destroy() body:Destroy() map:Destroy() plots:Destroy() Client:Destroy()
return answer_(out)
"""


def build_script():
    screens_check.MODULES = screens_check.with_needs(("JunkShop", "DeliveryCard", "NextPrize", "WeaponBar", "AttackInput"))
    return screens_check.build_script(BODY)


def check(result):
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    r = result["r"]
    get = r.get
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    row(get("quiet") is True and get("lesson") is True, "sem o State e no tutorial: a linha não aparece; a velocidade e o dinheiro sim")
    row(get("first") == ["FALTAM $300: MÁQUINA 3", True, 40, False, False, True], f"acabou o tutorial: a linha entra com a barra em 40% e sem botão, e a velocidade continua na tela ({get('first')})")
    row(get("grew") == ["FALTAM $120: MÁQUINA 3", 76], f"o dinheiro cresceu: o número e a barra andam ({get('grew')})")
    hides = get("hides") or []
    row(len(hides) == 10 and all(h[1] is True and h[2] is True for h in hides), f"some com malote, polícia, corrida, esteira, tonto, escondido, tutorial, cena, painel e oferta da loja, e volta ({hides})")
    speed = get("speed") or [False, "", "", False]
    row(speed[0] is True and speed[1] != speed[2] and speed[3] is True, f"a velocidade muda e o turbo entra com a linha na tela: os três juntos ({speed})")
    flip = get("flip") or [1, 0, True]
    row(flip[0] < 0.3 and flip[1] == 1 and flip[2] is False, f"a troca vira a plaquinha e ela termina aberta ({flip})")
    mala = get("mala") or ["", False, ""]
    row(mala[1] is True and mala[2].endswith(": MÁQUINA 3") and get("malaBar") is True, f"segura o prêmio um tempo e passa para a mala, com o relógio e a barra do servidor ({mala}, {get('malaBar')})")
    row(get("ready") == ["PRONTO! MALA COMUM", True, 100], f"a mala abriu: PRONTO!, barra cheia e a bolinha de tocar ({get('ready')})")
    row(get("goes") == ["Base", "Door", "MalaPoint", 1] or get("goes") == ["Base", "Door", "MalaPoint", 0], f"o toque traça a rota para casa, depois até a porta e até a bancada, e acaba ({get('goes')})")
    row(bool(get("turn")) and "PRONTO" not in get("turn"), f"ninguém foi buscar: ela dá a vez para outro prêmio ({get('turn')})")
    row(get("vault") == ["PEGUE NO COFRE: MÁQUINA 3", True, "Base", True], f"o resto está no cofre: manda pegar, e o X da rota cancela ({get('vault')})")
    row(get("buy") == ["PRONTO! MÁQUINA 3", "Base", "Base"], f"deu para comprar: na rua traça a rota, em casa abre a Base ({get('buy')})")
    row(get("mission") == ["PRONTO! MISSÃO +$480", True], f"missão pronta: o toque abre o celular ({get('mission')})")
    going = get("going") or ["", ""]
    row(going[0] == "PEGUE NO COFRE: MÁQUINA 3" and going[1] and going[1] != going[0], f"enquanto a pessoa vai buscar, o prêmio fica na linha; se ela desiste, dá a vez ({going})")
    row(get("shelf") == ["FALTA 1: TROFÉU DO BAIRRO", "PRONTO! TROFÉU DO BAIRRO", 100, "Base", "Shelf", True], f"a prateleira fechou: PRONTO!, barra cheia, e o toque leva até a estante ({get('shelf')})")
    places = get("room") or []
    row(len(places) == 8 and all(len(q) == 6 and not q[4] and q[1] >= 0 and q[2] >= 0 and q[5] is True for q in places), f"o lugar dela, com o maior texto: não encosta nos botões, no ! nem na velocidade ({places})")
    row(all(q[3] >= 44 for q in places[:6] if len(q) == 6), "no celular e no tablet o dedo tem pelo menos 44 px de altura para acertar")
    row(get("low") == [True, True], f"no celular de 320 px de altura quem não aparece é a linha; a velocidade fica ({get('low')})")
    row(get("ledge") == [True, True], f"com o celular em pé, o que mora em cima da pilha sobe com ela e desce quando ela some ({get('ledge')})")
    row(get("source") == ["MISSÃO: QUIOSQUE", True, True], f"um prêmio de fora entra pela NextPrize.Source, e um que quebra não derruba a linha ({get('source')})")
    row((get("calm") or ["", 0])[1] == 1, f"menos movimento: troca sem virar ({get('calm')})")
    row(get("english") == "$300 TO GO: MACHINE 3", f"em inglês ({get('english')})")
    fit = get("fit") or []
    row(len(fit) == 20 and all(f[2] for f in fit), f"os cinco momentos nas quatro telas ({[f[:3] for f in fit]})")
    small = [f for f in fit if f[4] > f[3] * 1.12]
    row(not small, f"o texto cabe no lugar dele sem encolher mais que um décimo ({small})")
    row(all(f[5] >= 12 for f in fit), "a letra tem pelo menos 12 px na tela")
    row(all(f[6] is True for f in fit), "em todos eles a velocidade e o dinheiro estão na tela")
    row([f[2].split(" ")[0] for f in fit if f[1] == "1_mala"] == ["MALA", "MALA", "MALA", "CASE"], f"o primeiro momento é o da mala ({[f[2] for f in fit if f[1] == '1_mala']})")
    return lines, bad


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    lines, over = game_check.sized([("proximo", script)])
    print("\n".join(lines))
    if over:
        print("FALHOU o script passa do tamanho que o Open Cloud aceita")
        return 1
    result = game_check.run_one("proximo", script, "240s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump({"shots": result.get("shots")}, f, ensure_ascii=False)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
