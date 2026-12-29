#!/usr/bin/env python3
"""
Confere o botão dos lugares (Assaltar, Pegar, Esconder...; PromptUI) na tela de quem joga, num servidor do Roblox de verdade: aparece,
segura no teclado, segura no toque com o botão andando, o dedo que sobe longe dele, some no meio, vários de uma vez, sem segurar, preso
embaixo (as cenas do roubo) e a volta ao botão do Roblox quando algo falha.

    python3 avenida/tools/smoke/prompt_check.py                  # confere
    python3 avenida/tools/smoke/prompt_check.py --dump ui.json   # também grava a árvore de cada tela (o estudo de composição usa)

Os módulos são os de avenida/src (PromptUI, PromptFilter). O prompt, o dedo, a câmera e os avisos do Roblox são dublês, com as regras que a
documentação do ProximityPrompt dá; o Style é conferido em prompts de verdade. Não exercitado: um dedo num celular de verdade, e o que o
Roblox faz com o prompt quando a câmera se mexe (ele mesmo pode soltar se o lugar sair da tela).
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

MODULES = ("UISound", "Skin", "UIKit", "Toy", "PanelKit", "ArmPhoto", "JunkShop", "ShineFX", "DeliveryCard", "HaulTag", "PrizeWords", "FriendPanel", "Juice", "PromptFilter", "PromptUI")
ART = ("toy_botao", "toy_anel", "toy_miolo", "toy_mao")


def client_source(name):
    text = screens_check.client_source(name)
    if name == "PromptUI":
        text = screens_check.swap(text, "root.InputBegan:Connect(", "_G.Tela.Down(root, ", name)
        text = screens_check.swap(text, "workspace.CurrentCamera", "_G.Tela.Camera", name)
        text = screens_check.swap(text, "ContentProvider:GetAssetFetchStatus(id)", "_G.Tela.Fetched(id)", name)
    return text


BODY = r"""
local ok, err = pcall(function()
	local P, CC = Config.UI.Prompt, Config.Cutscenes
	local PPS, UIS, RS = _G.Tela.ProximityPromptService, _G.Tela.UserInputService, _G.Tela.RunService
	local Key, Pad, Touch = Enum.ProximityPromptInputType.Keyboard, Enum.ProximityPromptInputType.Gamepad, Enum.ProximityPromptInputType.Touch
	Locale.Set("pt")
	PPS.PromptShown, PPS.PromptHidden, UIS.WindowFocusReleased = signal(), signal(), signal()
	UIS.GetStringForKeyCode = function(_, key) return if key == Enum.KeyCode.E then "E" else "" end
	UIS.GetImageForKeyCode = function() return "rbxasset://textures/ui/Controls/xboxX.png" end
	-- o teclado e o controle: o que está apertado agora (o botão pergunta, para quem já vinha segurando)
	local pressed = {}
	UIS.InputBegan = UIS.InputBegan or signal()
	UIS.IsKeyDown = function(_, key) return pressed[key] == true end
	UIS.IsGamepadButtonDown = function(_, _, key) return pressed[key] == true end
	local frame, down = nil, {}
	RS.BindToRenderStep = function(_, _, _, fn) frame = fn end
	RS.UnbindFromRenderStep = function() frame = nil end
	_G.Tela.Down = function(root, fn) down[root] = fn end
	_G.Tela.Fetched = function(id) return if string.find(id, "^estudo://") then Enum.AssetFetchStatus.Success else Enum.AssetFetchStatus.None end
	-- a câmera: olha de `from` para `to`; Slide anda com a imagem (px), como numa cena
	local Camera = { Slide = Vector2.zero, WorldToViewportPoint = function(self, p)
		local rel = self.CFrame:PointToObjectSpace(p)
		local f = view.Y / 2 / math.tan(math.rad(35))
		return Vector3.new(view.X / 2 - rel.X / rel.Z * f + self.Slide.X, view.Y / 2 + rel.Y / rel.Z * f + self.Slide.Y, -rel.Z)
	end }
	_G.Tela.Camera = Camera
	local function look(from, to) Camera.CFrame, Camera.Slide = CFrame.lookAt(from, to), Vector2.zero end
	look(Vector3.new(0, 5, 20), Vector3.new(0, 5, 0))

	local function part(at)
		local p = Instance.new("Part")
		p.Anchored, p.CFrame, p.Parent = true, CFrame.new(at), map
		return p
	end
	-- o prompt: conta quantas vezes a tela mandou segurar e soltar, e avisa como o Roblox
	local function newPrompt(key, verb, place, hold, at)
		local p = { ActionText = verb, ObjectText = place, HoldDuration = hold, Enabled = true, ClickablePrompt = true, KeyboardKeyCode = Enum.KeyCode.E, GamepadKeyCode = Enum.KeyCode.ButtonX,
			Style = Enum.ProximityPromptStyle.Custom, Parent = part(at), begins = 0, ends = 0, holding = false, changed = {}, there = true }
		p.GetAttribute = function(_, k) return if k == "ActionKey" then key else nil end
		p.GetPropertyChangedSignal = function(_, k) p.changed[k] = p.changed[k] or signal() return p.changed[k] end
		p.IsDescendantOf = function() return p.there end
		p.InputHoldBegin = function()
			p.begins += 1
			if p.HoldDuration > 0 then p.holding = true PPS.PromptButtonHoldBegan:Fire(p, player) else PPS.PromptTriggered:Fire(p, player) end
		end
		p.InputHoldEnd = function()
			p.ends += 1
			if p.holding then p.holding = false PPS.PromptButtonHoldEnded:Fire(p, player) end
		end
		return p
	end
	local function release(key)
		if pressed[key] then
			pressed[key] = nil
			UIS.InputEnded:Fire({ UserInputType = Enum.UserInputType.Keyboard, UserInputState = Enum.UserInputState.End, KeyCode = key })
		end
	end
	local function finish(p) p.holding = false PPS.PromptButtonHoldEnded:Fire(p, player) PPS.PromptTriggered:Fire(p, player) release(p.KeyboardKeyCode) end
	local function keyDown(p) pressed[p.KeyboardKeyCode] = true p.holding = true PPS.PromptButtonHoldBegan:Fire(p, player) end
	local function keyUp(p) p.holding = false PPS.PromptButtonHoldEnded:Fire(p, player) release(p.KeyboardKeyCode) end
	local function show(p, input) PPS.PromptShown:Fire(p, input) end
	local function hide(p) PPS.PromptHidden:Fire(p) end
	local function finger(state, kind) return { UserInputType = kind or Enum.UserInputType.Touch, UserInputState = state or Enum.UserInputState.Begin } end
	local function tick() frame(1 / 60) task.wait() end
	local function during(seconds, fn) local from = os.clock() while os.clock() - from < seconds do tick() if fn then fn() end end end
	local function screen(w, h) view = Vector2.new(w, h) end

	-- 0) o Style nos prompts de verdade: o que já está no mapa e o que chega depois
	local Filter, PromptUI = require(Client.PromptFilter), require(Client.PromptUI)
	local function realPrompt()
		local p = Instance.new("ProximityPrompt")
		p:SetAttribute("ActionKey", "PROMPT_ROB")
		p.Parent = part(Vector3.new(0, 500, 0))
		return p
	end
	local first = realPrompt()
	Filter.Start()
	r.before = first.Style.Name
	PromptUI.Start(Filter.SetStyle)
	local second = realPrompt()
	r.blink = first.Enabled == false
	task.wait(0.25)
	r.styles = { first.Style.Name, second.Style.Name, first.Enabled and second.Enabled }
	local gui = playerGui:FindFirstChild("AvenidaPrompts")
	local function buttons() local list = {} for _, b in gui:GetChildren() do if b.Name == "Prompt" and b.Active then table.insert(list, b) end end return list end
	local function buttonOf(verb) for _, b in buttons() do if b.Words.Verb.Text == verb then return b end end return nil end
	local function scaleOf(b) return b:FindFirstChildOfClass("UIScale"):GetAttribute("Base") end
	local function spot(b) return Vector2.new(b.Position.X.Offset, b.Position.Y.Offset) end
	local function rect(b) -- esquerda, cima, direita e baixo, em pixels da tela
		local k, at = scaleOf(b), spot(b)
		local half = P.Size / 2 * k
		return { at.X - half, at.Y - half, at.X - half + b.Size.X.Offset * k, at.Y + half }
	end
	local function ring(b) -- quantos graus da volta estão cheios
		local function side(half) return if half.Visible then half.Ring:FindFirstChildWhichIsA("UIGradient", true).Rotation else 0 end
		return math.max(side(b.Round.Right), side(b.Round.Left))
	end
	local function press(b, input) down[b](input) return input end
	local function world(p) local at = Camera:WorldToViewportPoint(p.Parent.Position) return Vector2.new(at.X, at.Y) end

	-- 1) aparece: tecla, verbo e nome, no lugar dele
	local shop = newPrompt("PROMPT_ROB", "Assaltar", "Pastelaria do Zé", 1, Vector3.new(0, 6, 0))
	show(shop, Key)
	during(0.4)
	local b = buttonOf("ASSALTAR")
	r.look = { b.Words.Verb.Text, b.Words.Place.Text, b.Round.Cap.Key.Text }
	r.size = { P.Size * scaleOf(b), b.Words.Verb.TextSize, b.Words.Place.TextSize }
	r.at = (spot(b) - world(shop)).Magnitude
	r.color = b.Round.Cap.Dome.ImageColor3 == require(Client.Skin).Tint(UIKit.Colors.Red)
	r.sprung = math.abs(b:FindFirstChildOfClass("UIScale").Scale - scaleOf(b)) < 0.01

	-- 2) teclado: quem segura é o Roblox; a volta e o verbo enchem no tempo do prompt
	PPS.PromptButtonHoldBegan:Fire(shop, { Name = "outra pessoa" })
	r.notMine = PromptUI.Holding() == nil
	local from = os.clock()
	keyDown(shop)
	during(0.5)
	local who, since = PromptUI.Holding()
	r.keyboard = { who == shop, math.abs((since or 0) - from) < 0.05, shop.begins, shop.ends }
	local part_ = (os.clock() - since) / shop.HoldDuration
	r.ring = { ring(b) / 360, part_, b.Words.Verb.UIGradient.Offset.X + 0.5 }
	keyUp(shop)
	during(0.4)
	r.empty = { ring(b), PromptUI.Holding() == nil }
	-- a língua troca com o botão na tela
	shop.ActionText = "Rob"
	shop.changed.ActionText:Fire()
	r.words = b.Words.Verb.Text
	shop.ActionText = "Assaltar"
	shop.changed.ActionText:Fire()
	-- controle: o desenho do botão dele
	show(shop, Pad)
	during(0.3)
	r.pad = { #buttons(), buttonOf("ASSALTAR").Round.Cap.Key.ClassName }
	hide(shop)
	during(0.3)
	r.hidden = #gui:GetChildren()

	-- 3) toque no celular: o botão anda com a câmera e o dedo fica parado
	screen(750, 381)
	show(shop, Touch)
	during(0.35)
	b = buttonOf("ASSALTAR")
	r.touchPx = P.Size * scaleOf(b)
	press(b, finger(Enum.UserInputState.Change)) -- o dedo que arrastava a câmera passou por cima
	press(b, finger(nil, Enum.UserInputType.MouseMovement))
	r.slide = shop.begins
	local one, other = press(b, finger()), finger()
	press(b, other)
	local before, far = spot(b), 0
	during(0.6, function() Camera.Slide += Vector2.new(-6, 3) far = math.max(far, (spot(b) - before).Magnitude) end)
	tick()
	r.walk = { shop.begins, shop.ends, far, (spot(b) - world(shop)).Magnitude }
	UIS.InputEnded:Fire(other)
	during(0.05)
	r.otherFinger = shop.ends
	r.touchHold = { (PromptUI.Holding()) == shop, ring(b) > 150 }
	UIS.InputEnded:Fire(one) -- longe do botão
	r.up = { shop.ends, PromptUI.Holding() == nil }
	during(0.05)
	r.once = shop.ends
	-- o dedo que sobe sem avisar, e a janela que perde o foco
	one = press(b, finger())
	one.UserInputState = Enum.UserInputState.End
	tick()
	press(b, finger())
	UIS.WindowFocusReleased:Fire()
	r.silent = { shop.begins, shop.ends }
	-- mouse: o clique que sobe em qualquer lugar é outro objeto
	press(b, finger(nil, Enum.UserInputType.MouseButton1))
	UIS.InputEnded:Fire(finger(Enum.UserInputState.End, Enum.UserInputType.MouseButton1))
	r.mouse = { shop.begins, shop.ends }
	Camera.Slide = Vector2.zero

	-- 4) some no meio: escondido, desligado, tirado do mapa
	local function lost(fn)
		shop.begins, shop.ends, shop.Enabled, shop.there = 0, 0, true, true
		hide(shop)
		show(shop, Touch)
		during(0.05)
		press(buttonOf("ASSALTAR"), finger())
		tick()
		fn()
		tick()
		local res = { shop.begins, shop.ends, PromptUI.Holding() == nil }
		during(0.25)
		table.insert(res, #buttons())
		return res
	end
	r.lost = { lost(function() hide(shop) end), lost(function() shop.Enabled = false end), lost(function() shop.there = false end) }
	-- nocaute: solta, e no chão não segura de novo; a tecla apertada também não vale
	r.knock = lost(function() body:SetAttribute("Knocked", true) end)
	press(buttonOf("ASSALTAR"), finger())
	keyDown(shop)
	tick()
	table.insert(r.knock, shop.begins)
	table.insert(r.knock, shop.ends)
	table.insert(r.knock, PromptUI.Holding() == nil)
	body:SetAttribute("Knocked", nil)

	-- 5) encheu: estoura, some e só volta se o lugar ainda valer
	shop.begins, shop.ends = 0, 0
	one = press(buttonOf("ASSALTAR"), finger())
	during(0.1)
	finish(shop)
	r.burst = { gui:FindFirstChild("Burst") ~= nil, #buttons(), PromptUI.Holding() == nil }
	during(P.After + 0.2)
	table.insert(r.burst, #buttons()) -- o dedo ainda está na tela
	UIS.InputEnded:Fire(one)
	during(0.1)
	table.insert(r.burst, #buttons())
	table.insert(r.burst, gui:FindFirstChild("Burst") == nil)
	keyDown(shop)
	finish(shop)
	hide(shop)
	during(P.After + 0.2)
	r.stay = #gui:GetChildren()

	-- 6) vários no celular: os dois mais perto têm texto, nenhum em cima do outro, cada um segura o seu
	root.CFrame = CFrame.new(0, 5, 3)
	local trio = { newPrompt("PROMPT_GRAB", "Pegar", "Coxinha dourada", 0.8, Vector3.new(0, 5, 0)), newPrompt("PROMPT_ROB", "Assaltar", "Pastelaria", 1, Vector3.new(1.5, 5.4, 0)), newPrompt("PROMPT_DOOR_OPEN", "Abrir", "", 0, Vector3.new(3, 4.6, -6)) }
	for _, p in trio do show(p, Touch) end
	during(0.7)
	r.many = { #buttons(), 0, 0 }
	for i, x in buttons() do
		if x.Words.Visible then r.many[2] += 1 end
		for j, y in buttons() do
			local m, n = rect(x), rect(y)
			if i < j and m[1] < n[3] and n[1] < m[3] and m[2] < n[4] and n[2] < m[4] then r.many[3] += 1 end
		end
	end
	r.farOne = buttonOf("ABRIR").Words.Visible
	out.shots.celular_varios = { w = view.X, h = view.Y, tree = round(dump(gui)) }
	one = press(buttonOf("PEGAR"), finger())
	tick()
	r.own = { trio[1].begins, trio[2].begins, trio[3].begins, (PromptUI.Holding()) == trio[1] }
	PromptUI.Dock(true)
	during(0.3)
	r.alone = 0
	for _, x in buttons() do if x.Visible then r.alone += 1 end end
	UIS.InputEnded:Fire(one)

	-- 7) sem segurar: um toque e pronto; o botão continua lá
	tick()
	one = press(buttonOf("ABRIR"), finger())
	r.tap = { trio[3].begins, gui:FindFirstChild("Burst") ~= nil, PromptUI.Holding() == nil }
	UIS.InputEnded:Fire(one)
	during(0.4)
	table.insert(r.tap, buttonOf("ABRIR") ~= nil)
	table.insert(r.tap, ring(buttonOf("ABRIR")))
	for _, p in trio do hide(p) end
	during(0.3)

	-- 8) preso embaixo, nas três telas: vai sem pular nem com a câmera cortando, não solta, não tampa o PULAR, e volta
	r.dock = {}
	for _, s in { { 1280, 720, Key }, { 750, 381, Touch }, { 390, 844, Touch } } do
		screen(s[1], s[2])
		look(Vector3.new(0, 5, 20), Vector3.new(0, 5, 0))
		shop.begins, shop.ends, shop.HoldDuration = 0, 0, 30
		show(shop, s[3])
		during(0.3)
		b = buttonOf("ASSALTAR")
		if s[3] == Key then keyDown(shop) else one = press(b, finger()) end
		tick()
		PromptUI.Dock(true)
		look(Vector3.new(2, 7, 9), if s[1] > 700 then Vector3.new(6, 5, 0) else Vector3.new(1, 3, 0)) -- a cena corta para outra câmera
		local last, jump, held = spot(b), 0, true
		during(0.8, function()
			jump = math.max(jump, (spot(b) - last).Magnitude)
			last = spot(b)
			held = held and (PromptUI.Holding()) == shop
		end)
		local box = rect(b)
		local small = UIKit.currentScale()
		local row = { jump = jump, held = held, ends = shop.ends, order = gui.DisplayOrder, bar = s[2] * (1 - CC.BarFrac) - box[4], middle = (box[1] + box[3]) / 2 - s[1] / 2, left = box[1], right = s[1] - box[3], small = small }
		PromptUI.Dock(false)
		during(0.8)
		row.home = (spot(b) - world(shop)).Magnitude
		row.still = (PromptUI.Holding()) == shop and shop.ends == 0
		PromptUI.Dock(true)
		during(0.2)
		if s[3] == Key then keyUp(shop) else UIS.InputEnded:Fire(one) end -- soltou no meio: volta sozinho
		during(P.Burst + 1)
		row.back = (spot(b) - world(shop)).Magnitude
		row.under = gui.DisplayOrder
		table.insert(r.dock, row)
		hide(shop)
		during(0.2)
	end
	-- pedir sem ninguém segurando não vale para o próximo
	screen(1280, 720)
	look(Vector3.new(0, 5, 20), Vector3.new(0, 5, 0))
	show(shop, Key)
	PromptUI.Dock(true)
	during(0.6)
	keyDown(shop)
	during(0.4)
	r.stale = (spot(buttonOf("ASSALTAR")) - world(shop)).Magnitude
	keyUp(shop)

	-- 9) os desenhos: cada tela parada, pela metade e presa embaixo; o lugar é o do caixa da Pastelaria no mapa
	local rx, rz = Config.Shops.Pastelaria.Start + Config.Route.ShopX, Config.Route.ShopZ
	local register = part(Vector3.new(rx, 8.8, rz))
	local wide, near = { Vector3.new(rx + 3, 14, rz - 17), Vector3.new(rx, 8, rz) }, { Vector3.new(rx - 5, 12, rz - 14), Vector3.new(rx, 8, rz) }
	local cut = { Vector3.new(rx - 7, 11.5, rz - 6.5), Vector3.new(rx + 1, 8.6, rz + 1) }
	hide(shop)
	during(0.2)
	shop.ObjectText = "Pastelaria"
	-- as faixas e o PULAR das cenas, como o Cutscenes os faz (só para o desenho)
	local function scenery()
		local screen_ = UIKit.create("ScreenGui", { Name = "Cena", ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = playerGui })
		for i = 0, 1 do UIKit.create("Frame", { Name = "Bar", AnchorPoint = Vector2.new(0, i), Position = UDim2.fromScale(0, i), Size = UDim2.fromScale(1, CC.BarFrac), BackgroundColor3 = Color3.new(), BorderSizePixel = 0, Parent = screen_ }) end
		local skip = UIKit.button({ Name = "Skip", AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -20, 1, -10), Size = UDim2.fromOffset(150, 46), BackgroundColor3 = UIKit.Colors.Gray, ZIndex = 5, Parent = screen_ }, Locale.T("TITLE_SKIP"), function() end)
		UIKit.autoScale(skip, Config.UI.Scale.SkipMul)
		local tree = round(dump(screen_))
		screen_:Destroy()
		return tree
	end
	for _, s in { { "pc", 1280, 720, Key }, { "celular", 750, 381, Touch }, { "empe", 390, 844, Touch } } do
		screen(s[2], s[3])
		shop.Parent, shop.HoldDuration = register, 60
		look(table.unpack(wide))
		show(shop, s[4])
		during(0.4)
		out.shots[s[1] .. "_parado"] = { w = view.X, h = view.Y, tree = round(dump(gui)) }
		look(table.unpack(near))
		if s[4] == Key then keyDown(shop) else one = press(buttonOf("ASSALTAR"), finger()) end
		during(0.4)
		local _, t = PromptUI.Holding()
		shop.HoldDuration = (os.clock() - t) / 0.5 -- a volta exatamente na metade
		frame(0)
		out.shots[s[1] .. "_metade"] = { w = view.X, h = view.Y, tree = round(dump(gui)) }
		shop.HoldDuration = 60
		look(table.unpack(cut))
		PromptUI.Dock(true)
		during(0.8)
		shop.HoldDuration = (os.clock() - t) / 0.7
		frame(0)
		out.shots[s[1] .. "_preso"] = { w = view.X, h = view.Y, tree = round(dump(gui)), scene = scenery() }
		if s[1] == "pc" then -- o estouro, em três momentos
			finish(shop)
			for i = 1, 3 do
				during(P.Burst * 0.17)
				out.shots["estouro_" .. i] = { w = view.X, h = view.Y, tree = round(dump(gui)) }
			end
		end
		if s[4] == Key then keyUp(shop) else UIS.InputEnded:Fire(one) end
		hide(shop)
		during(0.3)
	end
	-- cada ação com a sua cor, e sem as imagens (internet ruim, ou antes do envio)
	screen(1280, 720)
	look(Vector3.new(0, 5, 20), Vector3.new(0, 5, 0))
	r.plain = {}
	for i, withArt in { true, false } do
		_G.Tela.Fetched = function() return if withArt then Enum.AssetFetchStatus.Success else Enum.AssetFetchStatus.Loading end
		local list, clones = {}, {}
		for n, row in { { "PROMPT_ROB", 1.8 }, { "PROMPT_GRAB", 1 }, { "PROMPT_COLLECT", 0 }, { "PROMPT_SHOP", 0 }, { "HIDE_PROMPT", 0.5 }, { "PROMPT_DECODER", 3 }, { "PROMPT_DOOR_OPEN", 0 }, { "NATAL_PROMPT", 1 } } do
			local place = ({ PROMPT_ROB = "Joalheria", PROMPT_GRAB = "Coxinha dourada", PROMPT_COLLECT = "Cofre", PROMPT_SHOP = "Ferro-Velho", HIDE_PROMPT = "Moita", PROMPT_DECODER = "Porta", PROMPT_DOOR_OPEN = "", NATAL_PROMPT = "Presente de hoje" })[row[1]]
			local p = newPrompt(row[1], Locale.T(row[1]), place, row[2], Vector3.new(-9 + 9.5 * ((n - 1) % 2), 10 - 3 * math.floor((n - 1) / 2), 0))
			show(p, Key)
			table.insert(list, p)
		end
		keyDown(list[1])
		during(0.3)
		list[1].HoldDuration = 0.3 / 0.65
		during(0.02)
		for _, x in buttons() do
			x.Words.Visible = true
			if withArt then r.plain[1] = x.Round.Case.ClassName .. x.Round.Cap.Dome.ClassName .. x.Round.Right.Ring.ClassName else r.plain[2] = x.Round.Case.ClassName .. x.Round.Cap.Dome.ClassName .. x.Round.Right.Ring.ClassName end
		end
		out.shots[if withArt then "cores" else "sem_imagens"] = { w = view.X, h = view.Y, tree = round(dump(gui)) }
		keyUp(list[1])
		for _, p in list do hide(p) end
		during(0.3)
	end

	-- 9b) o primeiro roubo da vida, no celular: um toque basta, com o botão grande e a mão; depois dele, um toque só mostra SEGURE!
	screen(844, 390)
	attributes:SetAttribute("Tutorial", 1)
	local till = newPrompt("PROMPT_ROB", "Assaltar", "Pastelaria", 30, Vector3.new(0, 6, 0))
	till.Parent:SetAttribute("ShopId", "Pastelaria")
	local seen = {}
	PromptUI.Seen = function(input) table.insert(seen, input) end
	show(till, Touch)
	during(0.5)
	b = buttonOf("SEGURE!")
	r.lesson = { b ~= nil, b and P.Size * scaleOf(b), b and b.Round.Hand.Visible, b and spot(b).X / view.X, table.concat(seen, " ") }
	one = press(b, finger())
	during(0.1)
	UIS.InputEnded:Fire(one)
	during(0.4)
	r.oneTap = { (PromptUI.Holding()) == till, till.begins, till.ends, b.Round.Hand.Visible, b.Words.Verb.Text }
	one = press(b, finger()) -- outro toque no meio
	UIS.InputEnded:Fire(one)
	during(0.05)
	r.twoTaps = { (PromptUI.Holding()) == till, till.begins, till.ends }
	hide(till) -- saiu de perto
	during(0.3)
	r.leftTap = { PromptUI.Holding() == nil, till.ends }
	attributes:SetAttribute("Tutorial", 3)
	till.begins, till.ends = 0, 0
	show(till, Touch)
	during(0.4)
	b = buttonOf("ASSALTAR")
	one = press(b, finger())
	during(0.1)
	UIS.InputEnded:Fire(one)
	during(0.1)
	r.later = { till.begins, till.ends, b.Words.Verb.Text, b.Round:FindFirstChild("Hand") == nil, P.Size * scaleOf(b) }
	attributes:SetAttribute("Tutorial", nil)
	PromptUI.Seen = nil
	hide(till)
	during(0.3)

	-- 10) menos movimento: sem estouro, e o preso vai direto
	attributes:SetAttribute("LessMotion", true)
	shop.HoldDuration, shop.Parent = 30, part(Vector3.new(0, 6, 0))
	show(shop, Key)
	tick()
	keyDown(shop)
	PromptUI.Dock(true)
	tick()
	b = buttonOf("ASSALTAR")
	r.calm = { view.Y * (1 - CC.BarFrac) - rect(b)[4] }
	finish(shop)
	table.insert(r.calm, gui:FindFirstChild("Burst") == nil)
	attributes:SetAttribute("LessMotion", nil)
	hide(shop)

	-- 11) um erro no meio do segurar: solta, tira a tela e devolve o botão do Roblox; as cenas continuam sabendo quem segura
	shop.begins, shop.ends = 0, 0
	show(shop, Touch)
	tick()
	press(buttonOf("ASSALTAR"), finger())
	UIS.GetStringForKeyCode = function() error("teste: a tecla falhou") end
	show(newPrompt("PROMPT_ROB", "Assaltar", "Posto", 1, Vector3.new(0, 5, 0)), Key)
	r.fail = { shop.ends, playerGui:FindFirstChild("AvenidaPrompts") == nil, frame == nil, first.Style.Name, second.Style.Name, PPS.PromptShown:Count() }
	task.wait(0.25)
	table.insert(r.fail, first.Enabled and second.Enabled)
	keyDown(shop)
	table.insert(r.fail, (PromptUI.Holding()) == shop)
	keyUp(shop)
	-- e um erro já ao ligar
	local again = Client.PromptUI:Clone()
	again.Parent = Client
	RS.BindToRenderStep = function() error("teste: não liga") end
	require(again).Start(Filter.SetStyle)
	r.failStart = { first.Style.Name, playerGui:FindFirstChild("AvenidaPrompts") == nil }
	task.wait(0.2)
end)
if not ok then r.err = tostring(err) end
return HttpService:JSONEncode(out)
"""


def build():
    game = [(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Registry")]
    # o desenho precisa saber onde o degradê do verbo está
    prelude = screens_check.swap(screens_check.PRELUDE, "n.rot, n.colors, n.alphas = o.Rotation, {}, {}", "n.rot, n.colors, n.alphas, n.off = o.Rotation, {}, {}, { o.Offset.X, o.Offset.Y }", "screens_check")
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in dict.fromkeys(("PanelBits", *MODULES))]),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in sorted({*screens_check.icons_without_id(), *ART})) + " }",
        "local WEAPONS = {" + ", ".join(f'"{w}"' for w in screens_check.WEAPONS) + "}",
        museum_check.HEAD, prelude, BODY,
    ])


def check(result):
    lines, bad = [], 0
    get = result["r"].get

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok     " if ok else "FALHOU ") + text)

    def near(value, want, slack):
        return isinstance(value, (int, float)) and abs(value - want) <= slack

    row(not get("err"), f"o botão roda na tela sem erro {get('err') or ''}")
    row(get("before") == "Default" and get("blink") and get("styles") == ["Custom", "Custom", True], f"o Style vira Custom nos prompts do mapa e nos que chegam, e eles continuam ligados ({get('styles')})")
    row(get("look") == ["ASSALTAR", "PASTELARIA DO ZÉ", "E"] and get("at") < 0.5 and get("color"), f"aparece no lugar, com a tecla, o verbo e o nome ({get('look')}, a {get('at')} px)")
    size = get("size") or [0, 0, 0]
    row(size[1] >= 22 and size[2] >= 22 and 45 <= size[0] <= 70 and get("sprung"), f"pequeno, com o texto de 22 para cima, e a mola assenta ({size})")
    keyboard, ring = get("keyboard"), get("ring") or [0, 1, 0]
    row(get("notMine") and keyboard == [True, True, 0, 0], f"no teclado quem segura é o Roblox: a tela só sabe quem e desde quando ({keyboard})")
    row(near(ring[0], ring[1], 0.06) and near(ring[2], ring[0], 0.03) and get("empty") == [0, True], f"a volta e o verbo enchem no tempo do prompt e esvaziam ao soltar ({ring}, {get('empty')})")
    row(get("words") == "ROB" and get("pad") == [1, "ImageLabel"] and get("hidden") == 0, f"troca de língua e de controle com o botão na tela, e some ao se afastar ({get('words')}, {get('pad')}, sobram {get('hidden')})")
    row((get("touchPx") or 0) >= 45, f"no celular o botão tem 45 px ou mais ({get('touchPx')})")
    walk = get("walk") or [0, 9, 0, 99]
    row(get("slide") == 0 and walk[0] == 1 and walk[1] == 0 and walk[2] > 100 and walk[3] < 1.5 and get("touchHold") == [True, True], f"o dedo segura com o botão andando {walk[2]:.0f} px; o segundo dedo e o que passa por cima não contam ({walk})")
    row(get("otherFinger") == 0 and get("up") == [1, True] and get("once") == 1, f"só o dedo que apertou solta, em qualquer lugar da tela e uma vez só ({get('otherFinger')}, {get('up')})")
    row(get("silent") == [3, 3] and get("mouse") == [4, 4], f"solta também se o dedo some sem avisar, se a janela perde o foco, e com o mouse ({get('silent')}, {get('mouse')})")
    row(get("lost") == [[1, 1, True, 0], [1, 1, True, 1], [1, 1, True, 0]], f"escondido, desligado ou tirado do mapa no meio: solta ({get('lost')})")
    row(get("knock") == [1, 1, True, 1, 1, 2, True], f"nocauteado solta, e no chão nem o dedo nem a tecla seguram ({get('knock')})")
    row(get("burst") == [True, 0, True, 0, 1, True] and get("stay") == 0, f"encheu: estoura e some; volta só com o dedo fora e se o lugar ainda valer ({get('burst')}, {get('stay')})")
    row(get("many") == [3, 2, 0] and get("farOne") is False, f"três no celular: só os dois mais perto têm texto, e nenhum em cima do outro ({get('many')})")
    row(get("own") == [1, 0, 0, True] and get("alone") == 1, f"cada botão segura o seu, e preso embaixo ele fica sozinho ({get('own')}, {get('alone')})")
    row(get("tap") == [1, True, True, True, 360], f"sem segurar: um toque, o estouro, e o botão continua lá ({get('tap')})")
    for name, w, h, d in zip(("computador", "celular deitado", "celular em pé"), (1280, 750, 390), (720, 381, 844), get("dock") or [{}] * 3):
        # o PULAR das cenas: 270x83 de referência, a 20 px da direita e a 10 de baixo (Cutscenes)
        small = d.get("small") or 1
        clear = (d.get("right") or 0) > 270 * small + 20 or h * 0.89 - 12 <= h - 10 - 83 * small
        row(d.get("held") and d.get("ends") == 0 and near(d.get("bar"), 12, 1) and near(d.get("middle"), 0, 1) and d.get("left", -1) > 0 and clear and d.get("order") == 27,
            f"{name}: preso no meio de baixo, a {d.get('bar')} px da faixa, sem soltar ({d.get('left') or 0:.0f} px de cada lado, camada {d.get('order')})")
        row((d.get("jump") or 999) < 0.2 * max(w, h), f"{name}: vai andando mesmo com a câmera cortando (o maior passo: {d.get('jump') or 0:.0f} px)")
        row((d.get("home") or 0) < 1.5 and d.get("still") and (d.get("back") or 0) < 1.5 and d.get("under") == 4, f"{name}: Dock(false) devolve sem soltar, e soltar também devolve ({d.get('home')}, {d.get('back')}, camada {d.get('under')})")
    row((get("stale") if get("stale") is not None else 99) < 1, f"pedir para prender sem ninguém segurando não vale para o próximo ({get('stale')})")
    row(get("plain") == ["ImageLabelImageLabelImageLabel", "FrameFrameFrame"], f"sem as imagens o botão é desenhado inteiro com quadros ({get('plain')})")
    lesson, later = get("lesson") or [None, 0, None, 0, ""], get("later") or [None] * 4 + [99]
    row(lesson[0] and near(lesson[1], 80, 0.5) and lesson[2] is True and near(lesson[3], 0.62, 0.01) and lesson[4] == "Touch", f"o primeiro roubo no celular: botão grande, SEGURE!, a mão, ao alcance do dedão ({lesson})")
    row(get("oneTap") == [True, 1, 0, False, "ASSALTAR"] and get("twoTaps") == [True, 1, 0], f"nele um toque basta, e outro no meio não recomeça ({get('oneTap')}, {get('twoTaps')})")
    row(get("leftTap") == [True, 1], f"saiu de perto: solta ({get('leftTap')})")
    row(later[:4] == [1, 1, "SEGURE!", True] and later[4] < 50, f"depois do primeiro, um toque só mostra SEGURE! no botão de sempre ({later})")
    row(near((get("calm") or [99])[0], 12, 1) and get("calm")[1] is True, f"com menos movimento não estoura e o preso vai direto ({get('calm')})")
    row(get("fail") == [1, True, True, "Default", "Default", 0, True, True], f"um erro no meio: solta, tira a tela e volta o botão do Roblox, ligado ({get('fail')})")
    row(get("failStart") == ["Default", True], f"um erro ao ligar: fica o botão do Roblox ({get('failStart')})")
    warned = [q for q in result["logs"] if "[PromptUI]" in q["text"]]
    row(len(warned) == 2, f"cada erro avisa uma vez no Output ({len(warned)})")
    errors = [q["text"][:220] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[PromptFilter|\[Skin", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:3] if errors else ''}")
    return lines, bad


def main():
    script = build()
    if "--script" in sys.argv:
        print(script)
        return 0
    result = game_check.run_one("do botão dos lugares", script, "120s")
    if result is None:
        return 1
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump({"shots": result.get("shots", {})}, f, ensure_ascii=False)
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
