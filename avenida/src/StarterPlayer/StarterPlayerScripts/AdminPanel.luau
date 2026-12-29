--[[
	AdminPanel (ModuleScript em StarterPlayer > StarterPlayerScripts): o PAINEL DO DONO. Só abre para quem o servidor marcou (o atributo GameOwner), pelo botão
	DONO na faixa do MENU. A tela não decide nada: cada toque vira um pedido no remoto Admin, e o Game/Admin confere de novo quem está pedindo.
	  • RECADO: o papel, os dois alcances (este servidor; todos os servidores, em dois toques) e a chave do selo;
	  • PESSOAS: quem está aqui e o campo para achar outra conta pelo nome. Tocar numa abre a pessoa: VIP, expulsar, banir (o tempo, o motivo pronto e
	    dois toques) e tirar o banimento;
	  • REGISTRO: as últimas ações deste servidor.
	  AdminPanel.Start()   ouve o servidor (o ClientMain chama uma vez)
	  AdminPanel.Open()    abre na aba do recado
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AdminRules = require(Shared:WaitForChild("AdminRules"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Bits = require(script.Parent:WaitForChild("PanelBits"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local AdminPanel = {}

local A = Config.Admin
local P = A.Panel
local C = UI.Colors
local CENTER = Enum.TextXAlignment.Center
local PENCIL = Color3.fromHex("#8A82AB") -- o que está escrito num campo vazio
local ORANGE = Color3.fromHex("#FF9B1F")
local TABS = { { "Say", "mi_sino" }, { "People", "mi_amigos" }, { "Log", "mi_missoes" } }
local SURE = 0.4 -- (s) um toque duplo sem querer não vale como o segundo

type Person = { Id: number, Name: string, Display: string, Here: boolean, Vip: string?, Safe: boolean }

local player = Players.LocalPlayer
local shell: any = nil
local tab = "Say"
local state: { People: { Person }, Log: { any }, Seal: boolean }? = nil
local chosen: Person? = nil -- a pessoa aberta
local banning = false
local span: string?, why: string? = nil, nil
local draft, typed = "", "" -- o que está escrito nos campos (a janela se refaz quando o celular vira)
local asked: { What: string, At: number, Label: TextLabel?, Text: string }? = nil -- o pedido no ar
local paper: TextBox? = nil -- o papel do recado, com a aba dele aberta
local repaint: (() -> ())? = nil -- o que muda na aba quando chega um estado novo
local build: () -> ()

local function T(key: string): string
	return Locale.T(key)
end

---------------------------------------------------------------------
-- Os pedidos: um de cada vez
---------------------------------------------------------------------
local function remote(): any
	return ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Admin")
end

local function send(label: TextLabel?, what: string, ...: any)
	if asked and os.clock() - asked.At < A.Late then
		return
	end
	asked = { What = what, At = os.clock(), Label = label, Text = if label then label.Text else "" }
	if label then
		label.Text = T("ADM_SENDING")
	end
	remote():FireServer(what, ...)
end

local function refresh()
	remote():FireServer("Look")
end

-- o que não tem volta pede dois toques: no primeiro o botão pergunta, no segundo (sem ser um toque duplo) faz
local function twice(label: TextLabel, act: () -> ()): () -> ()
	local text, since = label.Text, nil :: number?
	return function()
		local now = os.clock()
		if since and now - since < SURE then
			return
		elseif since then
			since, label.Text = nil, text
			act()
			return
		end
		since, label.Text = now, T("ADM_AGAIN")
		UI.pulse(label, 0.1)
		task.delay(A.Again, function()
			if since == now then
				since, label.Text = nil, text
			end
		end)
	end
end

---------------------------------------------------------------------
-- As peças
---------------------------------------------------------------------
local function clear(host: Instance)
	for _, old in host:GetChildren() do
		if old:IsA("GuiObject") then
			old:Destroy()
		end
	end
end

local function place(props: { [string]: any }, x: number, y: number, w: number, h: number): { [string]: any }
	props.Position, props.Size = UDim2.fromOffset(x, y), UDim2.fromOffset(w, h)
	return props
end

-- um botão grande; o texto fica no meio ou, com um desenho e uma explicação, do lado dele. sure = pede dois toques
type Look = { Name: string, Text: string, Color: Color3, Icon: string?, Say: string?, Sure: boolean? }
local function action(host: Instance, look: Look, box: { number }, act: (TextLabel) -> ()): (TextButton, TextLabel)
	local button, label
	local run: () -> ()
	local w, h = box[3], box[4]
	button, label = UI.button(place({ Name = look.Name, BackgroundColor3 = look.Color, ZIndex = 4, Parent = host }, box[1], box[2], w, h), look.Text, function()
		run()
	end)
	local middle, letters = (h - 8) / 2, math.min(34, h * 0.5)
	if look.Icon and look.Say then
		local art = math.min(h + 2, 92)
		local left = art + 26
		PanelKit.Sticker(button, "Icon", look.Icon, UDim2.fromOffset(14 + art / 2, middle), art, 5, -6)
		label.Position, label.Size, label.TextXAlignment = UDim2.fromOffset(left, middle - letters + 1), UDim2.new(1, -left - 14, 0, letters), Enum.TextXAlignment.Left
		Bits.Text(button, "Say", look.Say, 24, { left, middle + 4, w - left - 14, 27 }, { Font = UI.NumberFont, StrokeThickness = 2.5, TextColor3 = C.Paper, ZIndex = 4 })
	else
		label.AnchorPoint, label.Position, label.Size = Vector2.new(0.5, 0.5), UDim2.new(0.5, 0, 0, middle), UDim2.new(1, -28, 0, letters)
	end
	local function go()
		act(label)
	end
	run = if look.Sure then twice(label, go) else go
	return button, label
end

local function field(host: Instance, name: string, hint: string, text: string, size: number): TextBox
	return UI.create("TextBox", {
		Name = name, BackgroundTransparency = 1, Font = UI.NumberFont, TextSize = size, TextColor3 = C.Ink, PlaceholderText = hint, PlaceholderColor3 = PENCIL, Text = text, ClearTextOnFocus = false,
		TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 5, Parent = host,
	})
end

local function vipOf(one: Person): (string?, string)
	return if one.Vip then UI.upper(T("ADM_VIP_" .. one.Vip)) else nil, if one.Vip == "Paid" then "Dinheiro" else "Epico"
end

---------------------------------------------------------------------
-- RECADO
---------------------------------------------------------------------
local function drawSay(host: Frame, w: number, h: number, thin: boolean)
	local buttons = if thin then 2 * P.ButtonH + P.Gap else P.ButtonH
	local tall = h - buttons - P.SealH - 2 * P.Gap - 4 -- o papel toma o que sobra
	local sheet = UI.create("Frame", place({ Name = "Paper", BackgroundColor3 = C.Paper, Skin = false, ZIndex = 4, Parent = host }, 0, 4, w, tall), { UI.corner(12), UI.border(C.Ink, 4) })
	for i = 1, math.floor((tall - 50) / P.Line) do
		UI.create("Frame", { Name = "Line", Position = UDim2.fromOffset(6, 12 + i * P.Line), Size = UDim2.new(1, -12, 0, 2), BackgroundColor3 = Color3.fromHex("#8FB8E8"), BackgroundTransparency = 0.45, BorderSizePixel = 0, ZIndex = 4, Parent = sheet })
	end
	local box = field(sheet, "Text", T("ADM_SAY_HOLD"), draft, P.Text)
	box.Position, box.Size = UDim2.fromOffset(20, 14), UDim2.new(1, -40, 1, -40)
	box.TextWrapped, box.TextYAlignment, box.LineHeight = true, Enum.TextYAlignment.Top, P.Line / (P.Text * 1.16)
	local count = UI.create("TextLabel", {
		Name = "Count", AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -14, 1, -7), Size = UDim2.fromOffset(120, 24), BackgroundTransparency = 1, Font = UI.NumberFont, TextSize = 23, TextColor3 = PENCIL,
		TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 5, Parent = sheet,
	})
	local function counted()
		local letters = utf8.len(box.Text)
		if letters == nil or letters > A.MaxChars then -- passou: corta na última letra que cabe
			box.Text = string.sub(box.Text, 1, if letters == nil then #draft else utf8.offset(box.Text, A.MaxChars + 1) - 1)
			letters = utf8.len(box.Text) or 0
		end
		draft = box.Text
		count.Text = letters .. "/" .. A.MaxChars
		count.TextColor3 = if letters == A.MaxChars then C.Red else PENCIL
	end
	box:GetPropertyChangedSignal("Text"):Connect(counted)
	counted()
	paper = box

	local y = tall + P.Gap + 4
	local each = if thin then w else (w - P.Gap) / 2
	local function say(scope: string): (TextLabel) -> ()
		return function(label)
			local _, bad = AdminRules.Clean(box.Text)
			if bad then
				PanelKit.Toast(bad, "bad")
				UI.shake(sheet)
			else
				send(label, "Say", scope, box.Text)
			end
		end
	end
	action(host, { Name = "Here", Text = T("ADM_SAY_Here"), Color = C.Blue }, { 0, y, each, P.ButtonH }, say("Here"))
	action(host, { Name = "All", Text = T("ADM_SAY_All"), Color = ORANGE, Sure = true }, { if thin then 0 else each + P.Gap, if thin then y + P.ButtonH + P.Gap else y, each, P.ButtonH }, say("All"))

	-- o selo: a chave liga e desliga
	local row = Toy.Card(host, place({ Name = "SealRow", ZIndex = 3 }, 0, h - P.SealH, w, P.SealH), "Noite")
	PanelKit.Sticker(row, "Icon", "dis_coroa", UDim2.new(0, 56, 0.5, -4), 74, 5, -6)
	local room = w - 112 - P.SwitchW - 40
	Bits.Text(row, "Title", T("ADM_MINE"), 28, { 108, 11, room, 30 }, { TextColor3 = C.Paper })
	Bits.Text(row, "Desc", T("ADM_MINE_DESC"), 23, { 108, 42, room, 26 }, { Font = UI.NumberFont, StrokeThickness = 2.5, TextColor3 = C.TextSoft })
	local switch, word
	switch, word = UI.button({
		Name = "Switch", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -16, 0.5, -3), Size = UDim2.fromOffset(P.SwitchW, P.SwitchH), BackgroundColor3 = C.Buy, ZIndex = 4, Parent = row,
	}, "", function()
		if state then
			send(word, "Seal", not state.Seal)
		end
	end)
	repaint = function()
		local on = state == nil or state.Seal
		word.Text = T(if on then "SETTINGS_ON" else "SETTINGS_OFF")
		switch.BackgroundColor3 = if on then C.Buy else C.Off
	end
end

---------------------------------------------------------------------
-- PESSOAS: a lista
---------------------------------------------------------------------
local function pick(one: Person)
	chosen, banning, span, why = one, false, nil, nil
	build()
end

local function row(host: Instance, one: Person, x: number, y: number, w: number)
	local card = Toy.Card(host, place({ Name = "Person" .. one.Id, ZIndex = 3 }, x, y, w, P.RowH), "Noite", function()
		pick(one)
	end)
	PanelKit.Face(card, one.Id, UDim2.fromOffset(12, 9), P.RowH - 24, 3, 14)
	local left, right = P.RowH + 2, 14
	local vip, tone = vipOf(one)
	local mark = if one.Id == player.UserId then T("ADM_YOU") elseif vip then "VIP" else nil
	if mark then
		local tag = Bits.Tag(card, "Mark", mark, if one.Id == player.UserId then "Lendario" else tone, UDim2.new(1, -56, 0.5, -3), 36, 4)
		right = tag.Size.X.Offset / 2 + 64
	end
	Bits.Text(card, "Display", one.Display, 28, { left, 11, w - left - right, 32 }, { Font = UI.NumberFont })
	Bits.Text(card, "Name", "@" .. one.Name, 23, { left, 44, w - left - right, 26 }, { Font = UI.NumberFont, StrokeThickness = 2.5, TextColor3 = C.TextSoft })
end

local function drawPeople(host: Frame, w: number, h: number, thin: boolean)
	local find = if thin then 200 else 240
	local slip = UI.create("Frame", place({ Name = "Paper", BackgroundColor3 = C.Paper, Skin = false, ZIndex = 4, Parent = host }, 0, 4, w - find - P.Gap, P.FieldH - 6), { UI.corner(12), UI.border(C.Ink, 4) })
	local box = field(slip, "Text", T("ADM_FIND_HOLD"), typed, P.Text)
	box.Position, box.Size = UDim2.fromOffset(20, 0), UDim2.new(1, -40, 1, 0)
	box:GetPropertyChangedSignal("Text"):Connect(function()
		typed = box.Text
	end)
	local function search(to: TextLabel?)
		if AdminRules.Name(box.Text) then
			send(to, "Find", box.Text)
		else
			PanelKit.Toast("ADM_NAME_BAD", "bad")
			UI.shake(slip)
		end
	end
	local _, label = action(host, { Name = "Find", Text = T("ADM_FIND"), Color = C.Blue }, { w - find, 0, find, P.FieldH }, search)
	box.FocusLost:Connect(function(enter: boolean?)
		if enter then
			search(label)
		end
	end)
	local top = P.FieldH + P.Gap
	local list = PanelKit.Scroller({ Name = "List", Position = UDim2.fromOffset(-6, top - 6), Size = UDim2.fromOffset(w + 12, h - top + 10), ZIndex = 3, Parent = host })
	UI.create("UIPadding", { PaddingLeft = UDim.new(0, 6), PaddingTop = UDim.new(0, 6), PaddingBottom = UDim.new(0, 8), Parent = list })
	local cols = if thin then 1 else 2
	local each = math.floor((w - 14 - (cols - 1) * P.Gap) / cols)
	repaint = function()
		clear(list)
		for i, one in if state then state.People else {} do
			row(list, one, (i - 1) % cols * (each + P.Gap), (i - 1) // cols * (P.RowH + 12), each)
		end
	end
end

---------------------------------------------------------------------
-- PESSOAS: uma pessoa, e o banimento
---------------------------------------------------------------------
local function drawFace(host: Frame, one: Person, w: number, h: number, thin: boolean)
	local card = Toy.Card(host, place({ Name = "Who", ZIndex = 3 }, 0, 0, w, h), "Raro")
	Toy.Rays(card, 0.16)
	local vip, tone = vipOf(one)
	local where = T(if one.Here then "ADM_HERE" else "ADM_AWAY")
	local face = if thin then h - 44 else math.min(w - 72, h - 138 - (if vip then 46 else 0)) -- o retrato toma o que sobra
	local x, room = if thin then face + 40 else 14, if thin then w - face - 56 else w - 28
	PanelKit.Face(card, one.Id, if thin then UDim2.fromOffset(20, 18) else UDim2.new(0.5, -face / 2, 0, 18), face, 3, 20)
	local y = if thin then (h - 8 - (if vip then 140 else 94)) / 2 else face + 28
	local align = if thin then Enum.TextXAlignment.Left else CENTER
	Bits.Text(card, "Display", one.Display, 32, { x, y, room, 36 }, { Font = UI.NumberFont, TextXAlignment = align })
	Bits.Text(card, "Name", "@" .. one.Name, 25, { x, y + 37, room, 28 }, { Font = UI.NumberFont, StrokeThickness = 2.5, TextXAlignment = align })
	Bits.Text(card, "Where", where, 23, { x, y + 68, room, 26 }, { Font = UI.NumberFont, StrokeThickness = 2.5, TextXAlignment = align, TextColor3 = Color3.fromHex("#FFF1A8") })
	if vip then
		local tag = Bits.Tag(card, "Mark", vip, tone, UDim2.new(), 38, 4)
		tag.Position = if thin then UDim2.fromOffset(x + tag.Size.X.Offset / 2, y + 120) else UDim2.new(0.5, 0, 0, y + 122)
	end
end

-- as fichas de escolher uma: `cols` por linha, cada uma com a largura que a palavra dela pede
local function chips(host: Instance, name: string, ids: { string }, prefix: string, now: string?, box: { number }, cols: number, choose: (string) -> ()): number
	local y = box[2]
	for first = 1, #ids, cols do
		local wides, total = {}, 0
		for i = first, math.min(first + cols - 1, #ids) do
			local wide = math.max(Bits.Wide(T(prefix .. ids[i]), 26) + 40, box[3] / cols * 0.8)
			table.insert(wides, wide)
			total += wide
		end
		local x, room = box[1], box[3] - (#wides - 1) * 10
		for i, wide in wides do
			local id = ids[first + i - 1]
			local on, w = id == now, wide / total * room
			local chip = Toy.Card(host, place({ Name = name .. id, ZIndex = 4 }, x, y, w, P.ChipH), if on then "Lendario" else "Noite", function()
				choose(id)
			end)
			Bits.Text(chip, "Word", T(prefix .. id), 26, { 8, 0, w - 16, P.ChipH - 6 }, { TextXAlignment = CENTER, TextColor3 = if on then C.White else C.Paper })
			x += w + 10
		end
		y += P.ChipH + 10
	end
	return y - 10 - box[2]
end

local function drawBan(host: Frame, one: Person, x: number, y: number, w: number, thin: boolean): number
	Bits.Text(host, "Span", T("ADM_SPAN"), 27, { x + 2, y, w, 30 }, { TextColor3 = C.Action })
	y += 36
	y += chips(host, "Span", AdminRules.Spans, "ADM_SPAN_", span, { x, y, w }, if thin then 2 else 4, function(id)
		span = id
		build()
	end) + P.Gap
	Bits.Text(host, "Why", T("ADM_WHY"), 27, { x + 2, y, w, 30 }, { TextColor3 = C.Action })
	y += 36
	y += chips(host, "Why", AdminRules.Reasons, "ADM_WHY_", why, { x, y, w }, 2, function(id)
		why = id
		build()
	end) + P.Gap + 4
	local ready = span ~= nil and why ~= nil
	local button, label = action(host, { Name = "Ban", Text = T("ADM_DO_Ban"), Color = if ready then C.Red else C.Off, Sure = ready }, { x, y, w, P.ButtonH }, function(word)
		if ready then
			send(word, "Ban", one.Id, span, why)
		else
			PanelKit.Toast("ADM_BAN_PICK", "bad")
		end
	end)
	label.TextColor3 = if ready then C.White else C.Mute
	button:SetAttribute("State", if ready then nil else "gray")
	return y + P.ButtonH
end

local function drawPerson(host: Frame, w: number, h: number, thin: boolean)
	local one = chosen :: Person
	local card = if thin then P.CardTall else P.CardW
	local back = 58
	drawFace(host, one, if thin then w else card, if thin then card else h - back - P.Gap, thin)
	local x, y, wide = if thin then 0 else card + P.Gap, if thin then card + P.Gap else 0, if thin then w else w - card - P.Gap
	if banning then
		drawBan(host, one, x, y, wide, thin)
	else
		local function add(id: string, icon: string, color: Color3, sure: boolean, act: (TextLabel) -> ())
			action(host, { Name = id, Text = T("ADM_DO_" .. id), Say = T("ADM_SAY_DO_" .. id), Icon = icon, Color = color, Sure = sure }, { x, y, wide, P.ActH }, act)
			y += P.ActH + P.Gap
		end
		if one.Vip == "Given" then
			add("NoVip", "mi_estrela", C.Purple, true, function(word)
				send(word, "Vip", one.Id, false)
			end)
		elseif one.Vip == nil then
			add("Vip", "mi_estrela", C.Purple, false, function(word)
				send(word, "Vip", one.Id, true)
			end)
		end
		if one.Safe then
			local note = Toy.Card(host, place({ Name = "Safe", ZIndex = 3 }, x, y, wide, P.ActH), "Noite")
			Bits.Text(note, "Text", T("ADM_SAFE"), 26, { 16, 4, wide - 32, P.ActH - 14 }, { Font = UI.NumberFont, StrokeThickness = 2.5, TextXAlignment = CENTER, Lines = 2 })
		else
			if one.Here then
				add("Kick", "mood_bravo", ORANGE, true, function(word)
					send(word, "Kick", one.Id)
				end)
			end
			add("Ban", "mi_cadeado", C.Red, false, function()
				banning, span, why = true, nil, nil
				build()
			end)
			if not one.Here then
				add("Unban", "mi_certo", C.Green, false, function(word)
					send(word, "Unban", one.Id)
				end)
			end
		end
	end
	action(host, { Name = "Back", Text = T("ADM_BACK"), Color = C.Gray }, { 0, h - back, if thin then w else card, back }, function()
		if banning then
			banning = false
		else
			chosen = nil
		end
		build()
	end)
	repaint = function() -- entrou, saiu ou ganhou o VIP: o cartão acompanha
		local found: Person? = nil
		for _, now in if state then state.People else {} do
			found = if now.Id == one.Id then now else found
		end
		if not found and one.Here then
			found = table.clone(one)
			found.Here = false
		end
		if found and (found.Vip ~= one.Vip or found.Here ~= one.Here) then
			chosen = found
			build()
		end
	end
end

---------------------------------------------------------------------
-- REGISTRO
---------------------------------------------------------------------
local function told(one: any): string
	local parts = { T("ADM_LOG_" .. one.What) }
	if one.Name then
		table.insert(parts, one.Name)
	end
	if one.Span and one.Why then
		table.insert(parts, T("ADM_SPAN_" .. one.Span))
		table.insert(parts, T("ADM_WHY_" .. one.Why))
	end
	return table.concat(parts, " · ") .. if one.Text then ": " .. one.Text else ""
end

local function drawLog(host: Frame, w: number, h: number)
	local list = PanelKit.Scroller({ Name = "List", Position = UDim2.fromOffset(-6, -2), Size = UDim2.fromOffset(w + 12, h + 6), ZIndex = 3, Parent = host })
	UI.create("UIPadding", { PaddingLeft = UDim.new(0, 6), PaddingTop = UDim.new(0, 6), PaddingBottom = UDim.new(0, 8), Parent = list })
	UI.create("UIListLayout", { Padding = UDim.new(0, 10), SortOrder = Enum.SortOrder.LayoutOrder, Parent = list })
	repaint = function()
		clear(list)
		local log = if state then state.Log else {}
		local room = w - 14 - 124
		for i, one in log do
			local text = told(one)
			local lines = math.clamp(math.ceil(Bits.Wide(text, 25, UI.NumberFont) / (room * 0.94)), 1, 3) -- o recado comprido ganha mais linhas
			local tall = P.LogH + (lines - 1) * 26
			local line = Toy.Card(list, { Name = "Line" .. i, LayoutOrder = i, Size = UDim2.fromOffset(w - 14, tall), ZIndex = 3 }, "Noite")
			Bits.Text(line, "At", os.date("%H:%M", one.At) :: string, 26, { 16, 0, 84, tall - 6 }, { TextColor3 = C.Action })
			Bits.Text(line, "Text", text, 25, { 108, 0, room, tall - 6 }, { Font = UI.NumberFont, StrokeThickness = 2.5, Lines = lines, TextWrapped = true })
		end
		if state and #log == 0 then
			Bits.Text(list, "None", T("ADM_LOG_NONE"), 27, { 0, 0, w - 20, 120 }, { Font = UI.NumberFont, StrokeThickness = 2.5, TextXAlignment = CENTER, TextColor3 = C.TextSoft, Lines = 3 })
		end
	end
end

---------------------------------------------------------------------
-- A janela
---------------------------------------------------------------------
build = function()
	if not shell then
		return
	end
	local body = shell.Body :: Frame
	clear(body)
	repaint, paper = nil, nil
	local w, h = shell.Room()
	local thin = w < P.NarrowW
	local each = (w - (#TABS - 1) * 10) / #TABS
	for i, one in TABS do
		local on = one[1] == tab
		local text = T("ADM_TAB_" .. one[1])
		local card = Toy.Card(body, place({ Name = "Tab" .. one[1], ZIndex = 3 }, (i - 1) * (each + 10), 0, each, P.TabH), if on then "Lendario" else "Noite", function()
			tab, chosen, banning = one[1], nil, false
			build()
		end)
		local size, art = if thin then 24 else 29, if thin then 42 else 52
		local wide = math.min(Bits.Wide(text, size) + 8, each - art - 20)
		local from = (each - art - 6 - wide) / 2
		PanelKit.Sticker(card, "Icon", one[2], UDim2.new(0, from + art / 2, 0.5, -4), art, 4, -4)
		Bits.Text(card, "Word", text, size, { from + art + 6, 0, wide, P.TabH - 6 }, { TextColor3 = if on then C.White else C.Mute })
	end
	local top = P.TabH + P.Gap
	local host = UI.create("Frame", place({ Name = "Page", BackgroundTransparency = 1, ZIndex = 3, Parent = body }, 0, top, w, h - top))
	if tab == "Say" then
		drawSay(host, w, h - top, thin)
	elseif tab == "Log" then
		drawLog(host, w, h - top)
	elseif chosen then
		drawPerson(host, w, h - top, thin)
	else
		drawPeople(host, w, h - top, thin)
	end
	local paint = repaint :: any
	if paint then
		paint()
	end
end

function AdminPanel.Open()
	if shell or player:GetAttribute("GameOwner") ~= true then
		return
	end
	tab, chosen, banning, asked = "Say", nil, false, nil
	local links: { RBXScriptConnection } = {}
	local mine: any = nil
	mine = PanelKit.Shell({
		Name = "Admin", Width = P.W, Height = P.H, TallHeight = P.TallH, Title = T("ADM_TITLE"),
		OnClose = function()
			for _, link in links do
				link:Disconnect()
			end
			if shell == mine then
				shell = nil
			end
		end,
	})
	shell = mine
	build()
	mine.Fitted.Event:Connect(build)
	table.insert(links, Players.PlayerAdded:Connect(refresh))
	table.insert(links, Players.PlayerRemoving:Connect(function()
		task.wait(0.5) -- (na hora do aviso a pessoa ainda está na lista do servidor)
		if shell == mine then
			refresh()
		end
	end))
	refresh()
end

local function answered(ok: any, key: any, args: any)
	local was = asked
	asked = nil
	if was and was.Label and was.Label.Parent and was.Label.Text == T("ADM_SENDING") then
		was.Label.Text = was.Text
	end
	if type(key) == "string" then
		PanelKit.Toast(key, if ok then "good" else "bad", args)
	end
	if ok and was then
		if was.What == "Say" then
			draft = ""
			if paper then
				paper.Text = ""
			end
		elseif was.What == "Kick" or was.What == "Ban" then
			chosen, banning = nil, false
			build()
		end
	end
	if repaint then
		repaint()
	end
end

function AdminPanel.Start()
	remote().OnClientEvent:Connect(function(kind: any, a: any, b: any, c: any)
		if kind == "State" and type(a) == "table" then
			state = a
			if repaint and not asked then
				repaint()
			end
		elseif kind == "Person" and type(a) == "table" then
			local before = banning and chosen and chosen.Id == a.Id
			chosen, banning = a, before == true
			if tab == "People" then
				build()
			end
		elseif kind == "Done" then
			answered(a, b, c)
		end
	end)
end

return AdminPanel
