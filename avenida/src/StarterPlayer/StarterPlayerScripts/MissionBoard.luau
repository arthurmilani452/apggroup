--[[
	MissionBoard (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Os desenhos das missões do dia: a segunda aba do mural dos GOLPES, o aviso no alto e o cartão de 7 carimbos ("Ladrão Fiel"). Só mostra e
	chama a função que recebeu: quem pede, espera a vez e toca os sons é o Missions; quem conta, paga e vira o dia é o servidor.
	  MissionBoard.Tabs(open, aba, pronto, pick)   as duas placas penduradas no alto do mural (PhonePanel); pronto = tem prêmio esperando
	  MissionBoard.Mount(open, state, act)         os três papéis e a tira do kit. state = State.Missions (At = quando chegou); act(número ou "Kit")
	  MissionBoard.Notice(host, order, notice)     o aviso no alto. notice = { Mission | Icon, Title, Text, Items?, Press? }; tocar nele o fecha
	                                               (e chama Press). Items = os do NatalScreenRules.Items, em figuras, depois do Text
	  MissionBoard.Card(state, take)               o cartão. state = { Stamp, Income }; take() pede o carimbo de hoje, também ao fechar no X.
	                                               Devolve o painel com Stamped(): o carimbo cai, e o cartão fecha sozinho
	  MissionBoard.Badge(parent, size)             a bolinha vermelha com "!"
	O nome de cada missão (MISSION_NAME_<tipo>) vai numa fita crepe, de canetão; o que fazer (MISSION_<tipo>), no papel.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local MissionRules = require(Shared:WaitForChild("MissionRules"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local PrizeWords = require(script.Parent:WaitForChild("PrizeWords"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local MissionBoard = {}

local C = UI.Colors
local M = Config.Missions
local S = Config.UI.Missions
local ORANGE, PURPLE = Color3.fromHex("#FF8A1F"), Color3.fromHex("#8A4BFF")
local PIN = { "#FF3B4A", "#FFC927", "#2F8DF0" }
local TAPE, MARKER, INK_RED = Color3.fromHex("#FFEDA6"), Enum.Font.PermanentMarker, Color3.fromHex("#E0263A") -- a fita crepe, o canetão e a tinta do carimbo
local TICK = 5 -- s entre as voltas do relógio das novas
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

-- a fita crepe, com o nome escrito de canetão
local function tape(parent: Instance, name: string, text: string, center: UDim2, w: number, h: number, tilt: number, z: number)
	local strip = UI.create("Frame", {
		Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = center, Size = UDim2.fromOffset(w, h), Rotation = tilt, BackgroundColor3 = TAPE, BackgroundTransparency = 0.04, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = parent,
	})
	UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -12, 0, h * 0.72), Text = text, Font = MARKER, TextColor3 = C.Ink, StrokeThickness = 0, Parent = strip })
end

-- um carimbo caindo no papel
local function slam(object: GuiObject)
	if not UI.lessMotion() then
		local scale = UI.create("UIScale", { Name = "Slam", Scale = 2.4, Parent = object })
		TweenService:Create(scale, TweenInfo.new(0.17, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Scale = 1 }):Play()
	end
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

-- o desenho de cada uma (Config.Missions.Kinds.Art; enquanto ele não tem ID, o Icon, que o jogo já tem). Cabe num quadro de w por h
local function art(parent: Instance, mission: any, w: number, h: number)
	local kind = M.Kinds[mission.Kind]
	local function put(name: string, image: string, x: number, y: number, size: number, tilt: number?): ImageLabel
		return PanelKit.Sticker(parent, name, image, UDim2.new(0.5, x, 0.5, y), size, if name == "Icon" then 5 else 6, tilt)
	end
	local own = kind.Art ~= nil and AssetIds[kind.Art] ~= nil
	local image = if own then kind.Art else mission.Icon or kind.Icon
	local size = math.min(w * 0.86, h * 0.98)
	if mission.Kind == "Melhorar" then
		size = math.min(w * 0.74, h * 0.96)
		put("Icon", image, -size * 0.1, 0, size)
		put("Up", "toy_seta", size * 0.4, -size * 0.1, size * 0.5, 6).ImageColor3 = Color3.fromHex("#5BE36B")
	elseif mission.Kind == "Fuga" then
		size = math.min(w * 0.72, h)
		put("Icon", "sirene", size * 0.3, size * 0.06, size * 0.7, 8)
		put("Face", if own then image else "cara_3", -size * 0.24, 0, size * (if own then 0.96 else 0.76), if own then 0 else -8)
	else
		put("Icon", image, 0, 0, size)
	end
end

local function title(mission: any): string
	return Locale.T("MISSION_" .. mission.Kind, { n = if M.Kinds[mission.Kind].Shops then PanelKit.Full(mission.Goal) else mission.Goal })
end

-- um papel. `flat` (tela deitada): a figura em cima; em pé: a figura do lado. `fresh`: acabou de ser pago com o mural aberto
local function note(parent: Instance, i: number, mission: any, box: Box, flat: boolean, fresh: boolean, act: () -> ())
	local w, h = box.W, box.H
	local paper = UI.create("Frame", {
		Name = "Mission" .. i, Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1, Rotation = if flat then ({ -1.1, 0.7, -0.6 })[i] else 0, ZIndex = 4, Parent = parent,
	})
	Toy.Shadow(paper, 0.55, 7, 2)
	Toy.Slice(paper, "Paper", "cartela", { ZIndex = 1 }, 0.55, C.White)
	local paid = mission.Paid
	local ready = not paid and mission.Have >= mission.Goal
	local pad = 15
	local shotW, shotH = if flat then w - 2 * pad else math.floor(w * 0.37), if flat then math.floor(h * 0.42) else h - 2 * pad
	local shot = rays(paper, "Shot", Color3.fromHex(M.Kinds[mission.Kind].Color), { Position = UDim2.fromOffset(pad, pad), Size = UDim2.fromOffset(shotW, shotH), Radius = 12, ZIndex = 3 })
	local under = if flat then 14 else 46 -- quanto da figura a fita cobre
	local front = UI.create("Frame", { Name = "Front", Position = shot.Position, Size = UDim2.fromOffset(shotW, shotH - under), BackgroundTransparency = 1, ZIndex = 4, Parent = paper })
	art(front, mission, shotW, shotH - under)
	tape(paper, "Name", Locale.T("MISSION_NAME_" .. mission.Kind), UDim2.fromOffset(pad + shotW / 2, pad + shotH - (if flat then 0 else 28)), shotW + (if flat then 12 else 16), 40, ({ -1.4, 1.2, -0.9 })[i], 7)
	Toy.Image(paper, "Pin", "toy_pino", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0, 3), Size = UDim2.fromOffset(36, 36), ImageColor3 = Color3.fromHex(PIN[i]), ZIndex = 8 })

	-- o lado das palavras: embaixo da figura, ou à direita dela
	local x, y = if flat then pad else shotW + 2 * pad + 8, if flat then shotH + pad + 24 else pad + 12
	local wide, foot = w - x - pad - (if flat then 0 else 6), h - pad -- foot: o pé do papel
	local head = if flat then 54 else 88
	if ready and flat then
		head = 0 -- já fez: o lugar é do prêmio e do botão
	else
		words(paper, "Title", title(mission), if flat then 27 else 40, { X = x, Y = y, W = wide, H = head }, { Top = not flat, TextXAlignment = if flat then CENTER else LEFT, TextTransparency = if paid then 0.45 else 0, ZIndex = 3 })
	end
	local tube, line = if flat then 34 else 44, if flat then 46 else 62
	local prizeY = foot - line
	if ready then
		local height = if flat then S.Take else S.Take + 10
		local button = foot - height - (if flat then 0 else 4)
		prizeY = (y + head + button - line) / 2 - (if flat then 4 else 0)
		UI.button({ Name = "Primary", Position = UDim2.fromOffset(x, button), Size = UDim2.fromOffset(wide, height), BackgroundColor3 = C.Buy, ZIndex = 5, Parent = paper }, Locale.T("MISSION_TAKE"), act)
	elseif paid then
		prizeY = (y + head + foot - line) / 2 -- sem a barra: o prêmio apagado fica no meio do que sobra
		UI.create("Frame", { Name = "Shade", Position = shot.Position, Size = shot.Size, BackgroundColor3 = C.White, BackgroundTransparency = 0.3, BorderSizePixel = 0, Skin = false, ZIndex = 6, Parent = paper }, { UI.corner(12) })
		local mark = UI.create("Frame", {
			Name = "Done", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(pad + shotW / 2, pad + (shotH - under) / 2), Size = UDim2.fromOffset(math.min(shotW - 26, 220), 76), Rotation = -9, BackgroundTransparency = 1, ZIndex = 9, Parent = paper,
		}, { UI.corner(14), UI.border(INK_RED, 6) })
		UI.label({ Name = "Text", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -26, 0, 48), Text = Locale.T("MISSION_DONE"), Font = UI.TitleFont, TextColor3 = INK_RED, StrokeThickness = 0, Parent = mark })
		if fresh then
			slam(mark)
		end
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
local function strip(open: any, parent: Instance, state: any, box: Box, flat: boolean, act: () -> ())
	local bar = UI.create("Frame", { Name = "Kit", Position = UDim2.fromOffset(box.X, box.Y), Size = UDim2.fromOffset(box.W, box.H), BackgroundTransparency = 1, ZIndex = 4, Parent = parent })
	Toy.Plate(bar, ORANGE, 0.62)
	local ready = state.Kit == "ready"
	local high = if flat then box.H else 78 -- a primeira linha
	local top = if flat then 0 else 6
	local icon = 64
	words(bar, "Text", Locale.T(if state.Kit == "paid" then "MISSIONS_KIT_PAID" else "MISSIONS_KIT"), 29, { X = 26, Y = top, W = 250, H = high }, { TextXAlignment = LEFT, ZIndex = 3 })
	local x = 282
	for _, prize in { { "fumaca", M.Kit.Smoke }, { "casca_banana", M.Kit.Banana } } do
		PanelKit.Sticker(bar, prize[1], prize[1], UDim2.fromOffset(x + icon / 2, top + high / 2), icon, 4)
		UI.label({ Name = prize[1] .. "N", Position = UDim2.fromOffset(x + icon + 2, top + high / 2 - 17), Size = UDim2.fromOffset(44, 34), Text = "x" .. prize[2], Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3, TextXAlignment = LEFT, ZIndex = 5, Parent = bar })
		x += icon + 60
	end
	if ready then
		-- as três feitas: o botão do kit entra no lugar do relógio
		local long = if flat then box.W - x - 16 else box.W - 24
		local tall = if flat then box.H - 14 else S.Take + 8
		UI.button({
			Name = "Primary", AnchorPoint = Vector2.new(1, 0.5), Position = if flat then UDim2.new(1, -12, 0.5, 0) else UDim2.new(1, -12, 1, -12 - tall / 2), Size = UDim2.fromOffset(long, tall), BackgroundColor3 = C.Buy, ZIndex = 6, Parent = bar,
		}, Locale.T("MISSION_TAKE"), act)
		return
	end
	local clock = words(
		bar, "Next", "", if flat then 27 else 29,
		if flat then { X = x + 4, Y = 0, W = box.W - x - 32, H = high } else { X = 26, Y = high - 2, W = box.W - 52, H = box.H - high - 10 },
		{ TextXAlignment = if flat then RIGHT else LEFT, ZIndex = 3 }
	)
	task.spawn(function() -- o relógio anda enquanto a página existir
		while clock:IsDescendantOf(open.Panel) do
			clock.Text = Locale.T("MISSIONS_NEXT", { time = span(state.Left - (os.clock() - (state.At or os.clock()))) })
			task.wait(TICK)
		end
	end)
end

function MissionBoard.Mount(open: any, state: any, act: (number | string) -> ())
	local seen = open.Seen or {} -- o que já estava pago da última vez que este mural mostrou: o carimbo só cai no que acabou de ser pago
	open.Seen = seen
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
			note(page, i, mission, { X = if flat then (i - 1) * (nw + gap) else 0, Y = top + (if flat then 0 else (i - 1) * (nh + gap)), W = nw, H = nh }, flat, mission.Paid and seen[i] == false, function()
				act(i)
			end)
			seen[i] = mission.Paid
		end
		strip(open, page, state, { X = 0, Y = if flat then h - foot else top + count * (nh + gap), W = w, H = foot }, flat, function()
			act("Kit")
		end)
	end
	draw()
	follow(open, page, draw)
end

---------------------------------------------------------------------
-- O aviso no alto: a missão que ficou pronta, ou o prêmio que ficou guardado
---------------------------------------------------------------------
function MissionBoard.Notice(host: GuiObject, order: number, notice: any): TextButton
	local N = S.Notice
	local card = UI.create("TextButton", { Name = "MissionCall", LayoutOrder = order, Text = "", AutoButtonColor = false, Selectable = false, Skin = false, Size = UDim2.fromOffset(N.W, N.H), Parent = host })
	Toy.Plate(card, C.Buy, 0.62)
	local size = N.H - 2 * N.Pad
	local face = UI.create("Frame", { Name = "Face", Position = UDim2.fromOffset(N.Pad + 4, N.Pad), Size = UDim2.fromOffset(size, size), BackgroundTransparency = 1, ZIndex = 2, Parent = card })
	if notice.Mission then
		art(face, notice.Mission, size * 1.1, size * 1.06)
	else
		PanelKit.Sticker(face, "Icon", notice.Icon, UDim2.fromScale(0.5, 0.5), size, 5)
	end
	local x = size + 2 * N.Pad + 8
	UI.label({ Name = "Title", Position = UDim2.fromOffset(x, 11), Size = UDim2.new(1, -x - 16, 0, 35), Text = notice.Title, Font = UI.TitleFont, TextColor3 = C.Buy, StrokeThickness = 3.5, TextXAlignment = LEFT, ZIndex = 2, Parent = card })
	local items = notice.Items or {}
	local long = N.W - x - 16
	if #items > 0 then
		long = TextService:GetTextSize(notice.Text, 27, UI.NumberFont, Vector2.new(4000, 400)).X + 4
	end
	words(card, "Text", notice.Text, 27, { X = x, Y = 45, W = long, H = 30 }, { TextXAlignment = LEFT, ZIndex = 2 })
	local at = x + long + 6
	for i, item in items do
		local amount = PrizeWords.Amount(item)
		local wide = TextService:GetTextSize(amount, 27, UI.NumberFont, Vector2.new(4000, 400)).X + 4
		if item.Kind ~= "Money" then
			PanelKit.Sticker(card, "Item" .. i, item.Icon, UDim2.fromOffset(at + 17, 60), 34, 2)
			at += 36
		end
		words(card, "Amount" .. i, amount, 27, { X = at, Y = 45, W = wide, H = 30 }, { TextXAlignment = LEFT, ZIndex = 2 })
		at += wide + 8
	end
	UI.popIn(card)
	local gone = false
	local function close()
		if not gone then
			gone = true
			UI.popOut(card, Config.UI.Motion.CloseTime)
		end
	end
	card.Activated:Connect(function()
		if not gone and notice.Press then
			notice.Press()
		end
		close()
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
		table.insert(list, { Icon = "decod_" .. string.lower(row.Decoder), Text = UI.upper(Locale.T("HUD_DEC_" .. row.Decoder)), Money = false })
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

function MissionBoard.Card(state: any, take: () -> ()): any
	local K = S.Card
	local open: any
	local asked, got = false, false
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
		local today = state.Stamp + 1
		for day = 1, 7 do
			local col, row = (day - 1) % cols, (day - 1) // cols
			local wide = if day == 7 then W - 2 * gap - col * (tw + gap) else tw -- o sétimo dia enche o resto da fila
			stamp(area, day, if day < today or (got and day == today) then "taken" elseif day == today then "today" else "next", { X = gap + col * (tw + gap), Y = gap + row * (th + gap), W = wide, H = th }, state.Income)
		end
		local y = h - foot
		local text = Locale.T(if got then "CARD_DONE" else "CARD_KEEP")
		if flat then
			words(page, "Keep", text, 28, { X = 6, Y = y, W = w - (if got then 12 else K.Take + 34), H = foot }, { TextXAlignment = if got then CENTER else LEFT, ZIndex = 3 })
		else
			words(page, "Keep", text, 30, { X = 0, Y = y, W = w, H = if got then foot else 76 }, { ZIndex = 3 })
		end
		if not got then
			UI.button({
				Name = "Primary", AnchorPoint = if flat then Vector2.new(1, 0.5) else Vector2.new(0.5, 1), Position = if flat then UDim2.fromOffset(w, y + foot / 2) else UDim2.fromOffset(w / 2, h),
				Size = UDim2.fromOffset(K.Take, S.Take + 4), BackgroundColor3 = C.Buy, ZIndex = 5, Parent = page,
			}, Locale.T("CARD_TAKE"), claim)
		end
	end
	draw()
	follow(open, page, draw)
	-- o servidor confirmou: o carimbo cai no dia de hoje, e o cartão fecha sozinho
	function open.Stamped()
		if got or page.Parent == nil then
			return
		end
		got = true
		draw()
		local tile = page:FindFirstChild("Day" .. state.Stamp + 1, true)
		local face = tile and tile:FindFirstChild("Stamp")
		if face then
			slam(face :: GuiObject)
		end
		task.delay(K.Stay, open.Close)
	end
	return open
end

return MissionBoard
