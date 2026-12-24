--[[
	MissionBoard (ModuleScript em StarterPlayer > StarterPlayerScripts)       ESTUDO: desenha com dados de mentira, ainda não está ligado
	As MISSÕES do dia no mural do celular (a segunda aba dos GOLPES), o aviso "missão cumprida" e o cartão de 7 dias.
	Só mostra: quem conta, dá o prêmio e vira o dia é o servidor.
	  MissionBoard.Tabs(open, aba, pronto, pick)   as duas placas penduradas no alto do mural (PhonePanel.Toggle); pronto = tem prêmio esperando
	  MissionBoard.Mount(open, state, act)         os três papéis e a tira do kit. state = State.Missions; act(número ou "Kit") pede o prêmio
	  MissionBoard.Notice(host, order, mission, press)   o aviso no alto; tocar nele abre o celular nas missões
	  MissionBoard.Card(state, take)               o cartão "PRÊMIO DO DIA". state = { Stamp, Income }; take() pede o carimbo de hoje
	  MissionBoard.Badge(parent, size)             a bolinha vermelha com "!"
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local MissionRules = require(Shared:WaitForChild("MissionRules"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MissionBoard = {}

local C = UI.Colors
local M = Config.Missions
local S = Config.UI.Missions
local ORANGE, PURPLE = Color3.fromHex("#FF8A1F"), Color3.fromHex("#8A4BFF")
local PIN = { "#FF3B4A", "#FFC927", "#2F8DF0" }
local TABS = { { "Heists", "PHONE_TITLE" }, { "Missions", "MISSIONS_TITLE" } }
local LEFT, CENTER, RIGHT = Enum.TextXAlignment.Left, Enum.TextXAlignment.Center, Enum.TextXAlignment.Right

type Box = { X: number, Y: number, W: number, H: number }

-- o texto que se lê (escuro, no papel): letra de no máximo `size` pixels de referência. A altura do rótulo é a das linhas dele, então a letra
-- acompanha a escala da tela (o UITextSizeConstraint não acompanha). `box`: onde ele fica; no meio da altura, ou no alto com top = true
local function words(parent: Instance, name: string, text: string, size: number, box: Box, props: { [string]: any }): TextLabel
	local _, breaks = string.gsub(text, "\n", "")
	local tall = math.min(box.H, size * (breaks + 1))
	props.Name, props.Text, props.TextColor3, props.StrokeThickness, props.Parent = name, text, C.Ink, 0, parent
	props.Position, props.Size = UDim2.fromOffset(box.X, box.Y + (if props.Top then 0 else (box.H - tall) / 2)), UDim2.fromOffset(box.W, tall)
	props.Top = nil
	return UI.label(props)
end

-- refaz quando o painel muda de tamanho (girou o celular), enquanto a página existir
local function follow(open: any, page: Instance, draw: () -> ())
	local fitted = open.Fitted.Event:Connect(draw)
	page.Destroying:Once(function()
		fitted:Disconnect()
	end)
end

local function span(seconds: number): string
	local minutes = math.max(1, math.ceil(seconds / 60))
	return if minutes >= 60 then Locale.T("MISSIONS_HOURS", { h = minutes // 60, m = minutes % 60 }) else Locale.T("MISSIONS_MINUTES", { m = minutes })
end

function MissionBoard.Badge(parent: Instance, size: number): Frame
	local badge = UI.create("Frame", {
		Name = "Badge", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(1, 0), Size = UDim2.fromOffset(size, size), BackgroundColor3 = C.Red, Skin = false, ZIndex = 9, Parent = parent,
	}, { UI.corner(99), UI.border(C.Ink, 3) })
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.8, 0.8), Font = UI.TitleFont, Text = "!", StrokeThickness = 0, ZIndex = 10, Parent = badge })
	return badge
end

---------------------------------------------------------------------
-- As abas: duas placas penduradas no alto. A aberta é a grande, laranja; a outra é menor, na cor da moldura
---------------------------------------------------------------------
function MissionBoard.Tabs(open: any, on: string, ready: boolean, pick: (string) -> ())
	local title = open.Panel.TitlePlate
	title.Visible = false
	local old = open.Panel:FindFirstChild("Tabs")
	if old then
		old:Destroy()
	end
	local bar = UI.create("Frame", { Name = "Tabs", Size = UDim2.fromScale(1, 0), BackgroundTransparency = 1, ZIndex = 8, Parent = open.Panel })
	local made = {}
	for _, tab in TABS do
		local mine = tab[1] == on
		local button = UI.bare({ Name = "Tab" .. tab[1], AnchorPoint = Vector2.new(0, 0.5), ZIndex = if mine then 2 else 1, Parent = bar }, "", function()
			if not mine then
				pick(tab[1])
			end
		end)
		local plate = Toy.Sign(button, Locale.T(tab[2]), if mine then ORANGE else PURPLE, UDim2.fromScale(0.5, 0.5), if mine then S.Tab else S.TabOff, 400, 1)
		button.Size = UDim2.fromOffset(plate.Size.X.Offset, S.Tab)
		if tab[1] == "Missions" and ready and not mine then
			MissionBoard.Badge(plate, 40).Position = UDim2.new(1, -8, 0, 6)
		end
		table.insert(made, button)
	end
	local function place()
		local wide = S.TabGap * (#made - 1)
		for _, button in made do
			wide += button.Size.X.Offset
		end
		local x = (open.Panel.Size.X.Offset - wide) / 2
		for _, button in made do
			button.Position = UDim2.fromOffset(math.floor(x), title.Position.Y.Offset)
			x += button.Size.X.Offset + S.TabGap
		end
	end
	place()
	follow(open, bar, place)
end

---------------------------------------------------------------------
-- Os papéis das missões
---------------------------------------------------------------------

-- o quadro colorido com raios. Sem o corte do PanelKit.Plate: ele comeria o contorno do kit nos cantos
local function rays(parent: Instance, name: string, color: Color3, props: { [string]: any }): Frame
	local plate = PanelKit.Plate(parent, name, color, props)
	plate.ClipsDescendants = false
	return plate
end

-- o desenho de cada uma, com o que o jogo já tem; cabe num quadro de w por h
local function art(parent: Instance, mission: any, w: number, h: number)
	local kind = mission.Kind
	local function put(name: string, image: string, x: number, y: number, size: number, tilt: number?): ImageLabel
		return PanelKit.Sticker(parent, name, image, UDim2.new(0.5, x, 0.5, y), size, if name == "Icon" then 5 else 6, tilt)
	end
	local size = math.min(w * 0.86, h * 0.94)
	if kind == "Vitrine" then
		put("Icon", "toy_janela_2", 0, 0, size)
		put("Item", "vip", 0, size * 0.12, size * 0.5, -5)
	elseif kind == "Melhorar" then
		size = math.min(w * 0.74, h * 0.94)
		put("Icon", "casa", -size * 0.1, 0, size)
		put("Up", "toy_seta", size * 0.4, -size * 0.1, size * 0.5, 6).ImageColor3 = Color3.fromHex("#5BE36B")
	elseif kind == "Fuga" then
		size = math.min(w * 0.72, h * 0.98)
		put("Icon", "sirene", size * 0.28, -size * 0.06, size * 0.76, 8)
		put("Face", "cara_3", -size * 0.27, size * 0.06, size * 0.74, -8)
	else
		put("Icon", mission.Icon or M.Kinds[kind].Icon, 0, 0, size, if kind == "Dinheiro" then -5 else 0)
	end
end

local function title(mission: any): string
	return Locale.T("MISSION_" .. mission.Kind, { n = if M.Kinds[mission.Kind].Shops then PanelKit.Full(mission.Goal) else mission.Goal })
end

-- um papel. `flat` (tela deitada): a figura em cima; em pé: a figura do lado
local function note(parent: Instance, i: number, mission: any, box: Box, flat: boolean, act: () -> ())
	local w, h = box.W, box.H
	local paper = UI.create("Frame", {
		Name = "Mission" .. i, Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1, Rotation = if flat then ({ -1.1, 0.7, -0.6 })[i] else 0, ZIndex = 4, Parent = parent,
	})
	Toy.Shadow(paper, 0.55, 7, 2)
	Toy.Slice(paper, "Paper", "cartela", { ZIndex = 1 }, 0.55, C.White)
	local done, paid = mission.Have >= mission.Goal, mission.Paid
	local pad = 15
	local shotW, shotH = if flat then w - 2 * pad else math.floor(w * 0.37), if flat then math.floor(h * 0.4) else h - 2 * pad
	local shot = rays(paper, "Shot", Color3.fromHex(M.Kinds[mission.Kind].Color), { Position = UDim2.fromOffset(pad, pad), Size = UDim2.fromOffset(shotW, shotH), Radius = 12, ZIndex = 3 })
	local front = UI.create("Frame", { Name = "Front", Position = shot.Position, Size = shot.Size, BackgroundTransparency = 1, ZIndex = 4, Parent = paper })
	art(front, mission, shotW, shotH)
	Toy.Image(paper, "Pin", "toy_pino", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0, 3), Size = UDim2.fromOffset(36, 36), ImageColor3 = Color3.fromHex(PIN[i]), ZIndex = 8 })

	-- o lado das palavras: embaixo da figura, ou à direita dela
	local x, y = if flat then pad else shotW + 2 * pad + 8, if flat then shotH + pad + 8 else pad + 12
	local wide, foot = w - x - pad - (if flat then 0 else 6), h - pad -- foot: o pé do papel
	local head = if flat then 60 else 88
	words(paper, "Title", title(mission), if flat then 28 else 40, { X = x, Y = y, W = wide, H = head }, { Top = not flat, TextXAlignment = if flat then CENTER else LEFT, TextTransparency = if paid then 0.45 else 0, ZIndex = 3 })
	if done and not paid then
		local height = if flat then S.Take else S.Take + 10
		UI.button({ Name = "Primary", Position = UDim2.fromOffset(x, foot - height - (if flat then 0 else 4)), Size = UDim2.fromOffset(wide, height), BackgroundColor3 = C.Buy, ZIndex = 5, Parent = paper }, Locale.T("MISSION_TAKE", { amount = PanelKit.Full(mission.Money) }), act)
		return
	end
	local tube, line = if flat then 34 else 44, if flat then 46 else 62
	local prizeY = foot - line
	if paid then
		prizeY = (y + head + foot - line) / 2 -- sem a barra: o prêmio apagado fica no meio do que sobra
		UI.create("Frame", { Name = "Shade", Position = shot.Position, Size = shot.Size, BackgroundColor3 = C.Ink, BackgroundTransparency = 0.45, BorderSizePixel = 0, Skin = false, ZIndex = 6, Parent = paper }, { UI.corner(12) })
		UI.label({ Name = "Done", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(pad + shotW / 2, pad + shotH / 2), Size = UDim2.fromOffset(shotW - 24, 66), Rotation = -6, Text = Locale.T("MISSION_DONE"), Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 4, ZIndex = 7, Parent = paper })
	else
		local bar, fill = Toy.Tube(paper, { Name = "Progress", Position = UDim2.fromOffset(x, prizeY - tube - (if flat then 6 else 14)), Size = UDim2.fromOffset(wide, tube), ZIndex = 3 }, C.Buy)
		fill(mission.Have / mission.Goal)
		local have = if M.Kinds[mission.Kind].Shops then PanelKit.Money(mission.Have) .. "/" .. PanelKit.Money(mission.Goal) else mission.Have .. "/" .. mission.Goal
		UI.label({ Name = "Count", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -30, 0, tube * 0.8), Text = have, Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 6, Parent = bar })
	end
	-- o prêmio: o malote e o dinheiro, como nas fotos dos golpes
	local money = "$" .. PanelKit.Full(mission.Money)
	local letters = line * 0.84
	local long = math.min(wide - line - 10, TextService:GetTextSize(money, letters, UI.TitleFont, Vector2.new(4000, 400)).X + 8)
	local start = if flat then x + math.floor((wide - line - 6 - long) / 2) else x
	PanelKit.Sticker(paper, "Bag", "malote", UDim2.fromOffset(start + line / 2, prizeY + line / 2), line + 6, 4, -4).ImageTransparency = if paid then 0.5 else 0
	UI.label({
		Name = "Money", Position = UDim2.fromOffset(start + line + 8, prizeY + line * 0.08), Size = UDim2.fromOffset(long, letters), Text = money, Font = UI.TitleFont, TextColor3 = if paid then C.Mute else C.Buy, StrokeThickness = if paid then 0 else 3,
		TextXAlignment = LEFT, ZIndex = 4, Parent = paper,
	})
end

-- a tira do pé: o kit de quem faz as três e quanto falta para as novas
local function strip(parent: Instance, state: any, box: Box, flat: boolean, act: () -> ())
	local bar = UI.create("Frame", { Name = "Kit", Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, box.H), BackgroundTransparency = 1, ZIndex = 4, Parent = parent })
	Toy.Plate(bar, ORANGE, 0.62)
	local ready = state.Kit == "ready"
	local high = if flat then box.H else 78 -- a primeira linha
	local top = if flat then 0 else 6
	local icon = 64
	words(bar, "Text", Locale.T(if state.Kit == "paid" then "MISSIONS_KIT_PAID" else "MISSIONS_KIT"), 31, { X = 26, Y = top, W = 250, H = high }, { TextXAlignment = LEFT, ZIndex = 3 })
	local x = 282
	for _, prize in { { "fumaca", M.Kit.Smoke }, { "casca_banana", M.Kit.Banana } } do
		PanelKit.Sticker(bar, prize[1], prize[1], UDim2.fromOffset(x + icon / 2, top + high / 2), icon, 4)
		UI.label({ Name = prize[1] .. "N", Position = UDim2.fromOffset(x + icon + 2, top + high / 2 - 17), Size = UDim2.fromOffset(44, 34), Text = "x" .. prize[2], Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3, TextXAlignment = LEFT, ZIndex = 5, Parent = bar })
		x += icon + 60
	end
	local time = Locale.T("MISSIONS_NEXT", { time = span(state.Left) })
	if ready then
		-- as três feitas: o botão do kit entra no lugar do relógio
		UI.button({
			Name = "Primary", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -12, 0.5, 0), Size = if flat then UDim2.fromOffset(box.W - x - 16, box.H - 14) else UDim2.fromOffset(box.W - 24, S.Take + 8), BackgroundColor3 = C.Buy, ZIndex = 6, Parent = bar,
		}, Locale.T("MISSIONS_KIT_TAKE"), act)
		if not flat then
			(bar:FindFirstChild("Primary") :: TextButton).Position = UDim2.new(1, -12, 1, -12 - (S.Take + 8) / 2)
		end
	elseif flat then
		words(bar, "Next", time, 27, { X = x + 4, Y = 0, W = box.W - x - 32, H = high }, { TextXAlignment = RIGHT, ZIndex = 3 })
	else
		words(bar, "Next", time, 29, { X = 26, Y = high - 2, W = box.W - 52, H = box.H - high - 10 }, { TextXAlignment = LEFT, ZIndex = 3 })
	end
end

function MissionBoard.Mount(open: any, state: any, act: (number | string) -> ())
	local page = UI.create("Frame", { Name = "Missions", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 3, Parent = open.Body })
	local function draw()
		page:ClearAllChildren()
		local w, h = open.Room()
		local flat = w > h -- a tela deitada: três papéis lado a lado
		local top = if flat then S.Top else S.TopTall
		local foot = if flat then S.Strip elseif state.Kit == "ready" then S.StripReady else S.StripTall
		local gap = if flat then S.Gap else S.GapTall
		local count = #state.List
		local nw = if flat then math.floor((w - gap * (count - 1)) / count) else w
		local nh = if flat then h - top - foot - gap else math.min(S.RowMax, math.floor((h - top - foot - gap * count) / count))
		for i, mission in state.List do
			note(page, i, mission, { X = if flat then (i - 1) * (nw + gap) else 0, Y = top + (if flat then 0 else (i - 1) * (nh + gap)), W = nw, H = nh }, flat, function()
				act(i)
			end)
		end
		strip(page, state, { X = 0, Y = if flat then h - foot else top + count * (nh + gap), W = w, H = foot }, flat, function()
			act("Kit")
		end)
	end
	draw()
	follow(open, page, draw)
end

---------------------------------------------------------------------
-- O aviso no alto: tocar nele abre o celular já nas missões
---------------------------------------------------------------------
function MissionBoard.Notice(host: GuiObject, order: number, mission: any, press: () -> ()): TextButton
	local N = S.Notice
	local card = UI.create("TextButton", { Name = "MissionCall", LayoutOrder = order, Text = "", AutoButtonColor = false, Selectable = false, Skin = false, Size = UDim2.fromOffset(N.W, N.H), Parent = host })
	Toy.Plate(card, C.Buy, 0.62)
	local size = N.H - 2 * N.Pad
	local face = UI.create("Frame", { Name = "Face", Position = UDim2.fromOffset(N.Pad + 4, N.Pad), Size = UDim2.fromOffset(size, size), BackgroundTransparency = 1, ZIndex = 2, Parent = card })
	art(face, mission, size * 1.1, size * 1.06)
	local x = size + 2 * N.Pad + 8
	UI.label({ Name = "Title", Position = UDim2.fromOffset(x, 11), Size = UDim2.new(1, -x - 16, 0, 35), Text = Locale.T("MISSION_CALL"), Font = UI.TitleFont, TextColor3 = C.Buy, StrokeThickness = 3.5, TextXAlignment = LEFT, ZIndex = 2, Parent = card })
	words(card, "Text", Locale.T("MISSION_CALL_SUB", { amount = PanelKit.Full(mission.Money) }), 27, { X = x, Y = 45, W = N.W - x - 16, H = 30 }, { TextXAlignment = LEFT, ZIndex = 2 })
	UI.popIn(card)
	local gone = false
	local function close()
		if not gone then
			gone = true
			UI.popOut(card, Config.UI.Motion.CloseTime)
		end
	end
	card.Activated:Connect(function()
		close()
		press()
	end)
	task.delay(N.Life, close)
	return card
end

---------------------------------------------------------------------
-- O cartão de 7 dias
---------------------------------------------------------------------

-- as figuras e as palavras do prêmio de um dia
local function gift(row: any, income: number): { { Icon: string, Text: string, Money: boolean } }
	local list = {}
	if row.Seconds then
		table.insert(list, { Icon = "malote", Text = "$" .. PanelKit.Full(MissionRules.Money(row.Seconds, income)), Money = true })
	end
	for _, item in { { "Banana", "casca_banana" }, { "Smoke", "fumaca" }, { "Parts", "pecas" } } do
		if row[item[1]] then
			table.insert(list, { Icon = item[2], Text = "x" .. row[item[1]], Money = false })
		end
	end
	if row.Decoder then
		table.insert(list, { Icon = "decod_" .. string.lower(row.Decoder), Text = "x1", Money = false })
	end
	return list
end

-- um quadradinho do cartão: "taken" (carimbado), "today" (o de hoje, verde com raios) ou "next"
local function stamp(parent: Instance, day: number, state: string, box: Box, income: number)
	local today, taken = state == "today", state == "taken"
	local grow = if today then 7 else 0
	local w, h = box.W + 2 * grow, box.H + 2 * grow
	local tile = UI.create("Frame", { Name = "Day" .. day, Position = UDim2.fromOffset(box.X - grow, box.Y - grow), Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1, ZIndex = if today then 6 else 4, Parent = parent })
	if today then
		Toy.Shadow(tile, 0.5, 8)
		rays(tile, "Today", C.Buy, { Size = UDim2.fromScale(1, 1), Radius = 18, ZIndex = 1 })
	else
		Toy.Plate(tile, if taken then C.Mute elseif day == 7 then C.Action else C.White, 0.46)
	end
	local foot = 36
	if taken then
		-- o carimbo: a cara do ladrão, um pouco torta, e PEGO! no lugar do prêmio
		PanelKit.Sticker(tile, "Stamp", "cara_3", UDim2.new(0.5, 0, 0, 10 + (h - foot - 22) / 2), math.min(h - foot - 22, w * 0.6), 5, ({ -12, 9, -7, 12, -9, 8, -10 })[day])
		UI.label({
			Name = "Got", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -9), Size = UDim2.fromOffset(math.min(w - 14, 162), foot), Text = Locale.T("CARD_TAKEN"), Font = UI.TitleFont, TextColor3 = C.Mute, StrokeThickness = 0, ZIndex = 4, Parent = tile,
		})
	else
		local list = gift(M.Card[day], income)
		local slot = math.min(w / #list, 176)
		local size = math.min(h - foot - 26, slot * 0.8)
		for i, item in list do
			local x = w / 2 + slot * (i - (#list + 1) / 2)
			PanelKit.Sticker(tile, "Icon" .. i, item.Icon, UDim2.fromOffset(x, 12 + size / 2), size, 3)
			UI.label({
				Name = "Amount" .. i, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0, x, 1, -9 - grow / 2), Size = UDim2.fromOffset(slot - 14, foot), Text = item.Text, Font = UI.TitleFont,
				TextColor3 = if today then C.White elseif item.Money then C.Buy else C.Action, StrokeThickness = 3, ZIndex = 4, Parent = tile,
			})
		end
	end
	-- o número do dia numa bolinha; hoje, uma etiqueta
	if today then
		local tag = UI.create("Frame", { Name = "Tag", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(38, 16), Size = UDim2.fromOffset(98, 38), Rotation = -7, BackgroundColor3 = C.Action, Skin = false, ZIndex = 7, Parent = tile }, { UI.corner(8), UI.border(C.Ink, 3) })
		UI.label({ Name = "TagText", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(84, 30), Text = Locale.T("CARD_TODAY"), Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 8, Parent = tag })
	else
		local ball = UI.create("Frame", { Name = "Number", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(20, 20), Size = UDim2.fromOffset(38, 38), BackgroundColor3 = if taken then C.Mute else C.Blue, Skin = false, ZIndex = 7, Parent = tile }, { UI.corner(99), UI.border(C.Ink, 3) })
		UI.label({ Name = "Day", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(30, 28), Text = tostring(day), Font = UI.TitleFont, StrokeThickness = 0, ZIndex = 8, Parent = ball })
	end
end

function MissionBoard.Card(state: any, take: () -> ())
	local K = S.Card
	local open: any
	local asked = false
	local function claim()
		if not asked then
			asked = true
			take()
		end
	end
	open = PanelKit.Shell({ Name = "DayCard", Width = K.W, Height = K.H, TallHeight = K.TallH, Title = Locale.T("CARD_TITLE"), HeaderColor = Color3.fromHex(K.Color), OnClose = claim }) -- fechar também pega: nada fica para trás
	local page = UI.create("Frame", { Name = "Days", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 3, Parent = open.Body })
	local function draw()
		page:ClearAllChildren()
		local w, h = open.Room()
		local flat = w > h
		local cols, rows = if flat then 4 else 3, if flat then 2 else 3
		local gap, foot = K.Gap, if flat then K.Foot else K.FootTall
		local area = rays(page, "Board", Color3.fromHex(K.Back), { Position = UDim2.fromOffset(-6, 0), Size = UDim2.fromOffset(w + 12, h - foot - 10), Radius = 18, ZIndex = 2 })
		local W, H = w + 12, h - foot - 10
		local tw, th = (W - gap * (cols + 1)) / cols, (H - gap * (rows + 1)) / rows
		for day = 1, 7 do
			local col, row = (day - 1) % cols, (day - 1) // cols
			local wide = if day == 7 then W - 2 * gap - col * (tw + gap) else tw -- o sétimo dia enche o resto da fila
			stamp(area, day, if day <= state.Stamp then "taken" elseif day == state.Stamp + 1 then "today" else "next", { X = gap + col * (tw + gap), Y = gap + row * (th + gap), W = wide, H = th }, state.Income)
		end
		local y = h - foot
		if flat then
			words(page, "Keep", Locale.T("CARD_KEEP"), 28, { X = 6, Y = y, W = w - K.Take - 34, H = foot }, { TextXAlignment = LEFT, ZIndex = 3 })
		else
			words(page, "Keep", Locale.T("CARD_KEEP"), 30, { X = 0, Y = y, W = w, H = 76 }, { ZIndex = 3 })
		end
		UI.button({
			Name = "Primary", AnchorPoint = if flat then Vector2.new(1, 0.5) else Vector2.new(0.5, 1), Position = if flat then UDim2.fromOffset(w, y + foot / 2) else UDim2.fromOffset(w / 2, h),
			Size = UDim2.fromOffset(K.Take, S.Take + 4), BackgroundColor3 = C.Buy, ZIndex = 5, Parent = page,
		}, Locale.T("CARD_TAKE"), function()
			open.Close()
		end)
	end
	draw()
	follow(open, page, draw)
	return open
end

return MissionBoard
