--[[
	GuardPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	GUARDAS DA CASA (Config.HomeGuards): um cartão para o cachorro do quintal e outro para o segurança do salão. Cada um mostra quem mora ali (ou o
	primeiro, para quem ainda não tem ninguém), a força dele em barrinhas, o vulto do próximo e o botão com o preço. O nome do cachorro se escolhe numa
	lista pronta. Comprou o cachorro: o painel fecha, para a pessoa ver a caixa chegar no quintal (HomeDogs); e o segurança, com ela dentro do salão: ele está
	chegando pela porta (StaffDoor).
	VISUAIS RAROS: a galeria, no lugar dos cartões. O de sempre e os cinco que se levam com biscoitos de ouro (os dos presentes por tempo de jogo); só
	mudam o jeito do cachorro. Trocou: se der para filmar (GuardPanel.Stage, do HomeDogs), o painel sai da frente da transformação.
	Quem confere é o servidor (Buy "Dog" e "Guard", as regras no PurchaseRules; Remotes.HomeGuards "Name" e "Look", as do LookRules).
	  GuardPanel.Open(snapshot, view?)   view = "Looks": já na galeria
	  GuardPanel.Update(snapshot)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local LookRules = require(Shared:WaitForChild("LookRules"))
local Rules = require(Shared:WaitForChild("HomeGuardRules"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local GuardPanel = {}
GuardPanel.Stage = nil :: (() -> boolean)? -- o cachorro está em casa, calmo, e dá para filmar?

local C = UI.Colors
local L = Config.UI.Guards
local H = Config.HomeGuards
local SHADE = Color3.fromHex("#2A2350") -- o vulto do próximo
local SIDES = {
	{ Kind = "Dog", Art = "cao_", Name = "DOG_", Say = "DOG_SAY_", Where = "GUARDS_DOG", Take = "GUARDS_ADOPT", Power = "GUARDS_BITE", Levels = H.Dog.Levels },
	{ Kind = "Guard", Art = "seg_", Name = "GUARD_", Say = "GUARD_SAY_", Where = "GUARDS_GUARD", Take = "GUARDS_HIRE", Power = "GUARDS_HIT", Levels = H.Guard.Levels },
}
local BARS = { Health = Color3.fromHex("#4BE06F"), Damage = Color3.fromHex("#FF6A4D"), Speed = Color3.fromHex("#3FC3FF") }

type Card = { Paint: (Rules.Save) -> (), Place: (number, number, number, number) -> (), Frame: Frame }

local latest: any = nil
local shell: PanelKit.PanelShell? = nil
local repaint: (() -> ())? = nil

local function saveOf(snap: any): Rules.Save
	return Rules.Clean(if type(snap) == "table" then snap.Guards else nil)
end

-- um número do nível: o do cachorro está no próprio nível; o do segurança, na ficha dele (Config.Guards)
local function force(def: any, key: string): number?
	local kind = Config.Guards[def.Kind]
	return def[key] or (kind and kind[key]) or nil
end

local function top(list: { any }, key: string): number
	local most = 0
	for _, def in list do
		most = math.max(most, force(def, key) or 0)
	end
	return most
end

-- um cartão: quem mora ali, a força e a compra do próximo
local function buildCard(body: Instance, side: any, rename: () -> ()): Card
	local levels = side.Levels
	local colors = L.Colors[side.Kind]
	local frame = UI.create("Frame", { Name = side.Kind, BackgroundColor3 = Color3.fromHex(colors[1]), ZIndex = 4, Parent = body }, { UI.corner(18), UI.border(C.Ink, 3) })
	Toy.Image(frame, "Glow", "kit_raios", { Position = UDim2.fromOffset(4, 4), Size = UDim2.new(1, -8, 1, -8), ImageTransparency = 0.72, ScaleType = Enum.ScaleType.Crop, ZIndex = 4 })
	local picture = Toy.Image(frame, "Picture", side.Art .. 1, { ScaleType = Enum.ScaleType.Fit, ZIndex = 6 })
	-- onde ele trabalha, num papelzinho torto
	local tag = UI.create("Frame", { Name = "Where", Position = UDim2.fromOffset(12, 10), Size = UDim2.fromOffset(L.TagW, L.TagH), Rotation = -2, BackgroundTransparency = 1, ZIndex = 8, Parent = frame })
	Toy.Plate(tag, C.Ink, 0.36)
	UI.label({ Name = "Text", Position = UDim2.fromOffset(10, 3), Size = UDim2.new(1, -20, 1, -6), Text = Locale.T(side.Where), Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 9, Parent = tag })
	-- os cinco: uma bolinha por nível
	local dots: { Frame } = {}
	for n in levels do
		dots[n] = UI.create("Frame", { Name = "Dot" .. n, AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -14 - (#levels - n) * (L.Dot + 5), 0, 14), Size = UDim2.fromOffset(L.Dot, L.Dot), Skin = false, ZIndex = 8, Parent = frame }, {
			UI.corner(99), UI.border(C.Ink, 3),
		})
	end
	-- a força
	local rows: { { Key: string, Label: TextLabel, Tube: Frame, Fill: (number, Color3?, number?) -> () } } = {}
	for _, row in { { "Health", "GUARDS_LIFE" }, { "Damage", side.Power }, { "Speed", "GUARDS_SPEED" } } do
		if force(levels[1], row[1]) then
			local label = UI.label({ Name = row[1], Size = UDim2.fromOffset(10, 24), Text = Locale.T(row[2]), Font = UI.TitleFont, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 3, ZIndex = 7, Parent = frame })
			local tube, fill = Toy.Tube(frame, { Name = row[1] .. "Tube", Size = UDim2.fromOffset(10, L.TubeH), ZIndex = 7 }, BARS[row[1]])
			table.insert(rows, { Key = row[1], Label = label, Tube = tube, Fill = fill })
		end
	end
	local name = UI.label({ Name = "Who", Text = "", Font = UI.TitleFont, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 4, ZIndex = 8, Parent = frame })
	local say = UI.label({ Name = "Say", Text = "", TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 2.5, ZIndex = 8, Parent = frame })
	-- o próximo: o vulto numa roda, e quem é
	local wheel = UI.create("Frame", { Name = "Next", AnchorPoint = Vector2.new(0, 1), BackgroundColor3 = Color3.fromHex("#FFF6DC"), Skin = false, ZIndex = 7, Parent = frame }, { UI.corner(99), UI.border(C.Ink, 4) })
	local shape = Toy.Image(wheel, "Shape", side.Art .. 2, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.94, 0.94), ImageColor3 = SHADE, ScaleType = Enum.ScaleType.Fit, ZIndex = 8 })
	local coming = UI.label({ Name = "Coming", Text = "", Font = UI.TitleFont, TextColor3 = C.Gain, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 3, ZIndex = 8, Parent = frame })
	local button: TextButton, caption: TextLabel
	button, caption = UI.button({ Name = "Buy" .. side.Kind, AnchorPoint = Vector2.new(1, 1), BackgroundColor3 = C.Gray, Radius = 16, ZIndex = 8, Parent = frame }, "", function()
		if PanelKit.Buy(button, side.Kind, nil, latest) and shell and (side.Kind == "Dog" or Players.LocalPlayer:GetAttribute("HomeIn") ~= nil) then
			shell.Close() -- a caixa está caindo no quintal; o segurança, entrando no salão
		end
	end)
	-- o nome do cachorro
	local pen: TextButton? = nil
	if side.Kind == "Dog" then
		pen = UI.button({ Name = "Rename", AnchorPoint = Vector2.new(1, 0), Size = UDim2.fromOffset(L.PenW, L.PenH), BackgroundColor3 = C.Purple, Radius = 14, ZIndex = 9, Parent = frame }, Locale.T("GUARDS_NAME"), rename)
	end

	local wide, high, had, shown = 0, 0, -1, false
	local function lay(hasNext: boolean, named: boolean)
		local art = math.min(high - L.HeadH - (if hasNext then L.FootH else L.FootShort), wide * L.ArtFrac[side.Kind])
		local y = L.HeadH + art
		picture.Position, picture.Size = UDim2.fromOffset(8, L.HeadH - 4), UDim2.fromOffset(art, art)
		local x = art + 22
		local step = L.BarStep
		local first = L.HeadH + (art - #rows * step) / 2 - 4
		for i, row in rows do
			row.Label.Position, row.Label.Size = UDim2.fromOffset(x, first + (i - 1) * step), UDim2.fromOffset(wide - x - 16, 24)
			row.Tube.Position, row.Tube.Size = UDim2.fromOffset(x - 2, first + (i - 1) * step + 24), UDim2.fromOffset(wide - x - 12, L.TubeH)
		end
		name.Position, name.Size = UDim2.fromOffset(16, y), UDim2.fromOffset(wide - 32 - (if named then L.PenW + 8 else 0), 40)
		say.Position, say.Size = UDim2.fromOffset(16, y + 40), UDim2.fromOffset(wide - 32, 26)
		if pen then
			pen.Position = UDim2.new(1, -12, 0, y - 2)
		end
		wheel.Position, wheel.Size = UDim2.new(0, 14, 1, -12), UDim2.fromOffset(L.Next, L.Next)
		local left = if hasNext then L.Next + 24 else 12
		coming.Position, coming.Size = UDim2.new(0, left + 4, 1, -12 - L.Next), UDim2.fromOffset(wide - left - 20, 24)
		button.Position, button.Size = UDim2.new(1, -12, 1, -12), UDim2.fromOffset(wide - left - 12, L.ButtonH)
	end
	local card = { Frame = frame } :: any
	function card.Place(x: number, y: number, w: number, h: number)
		frame.Position, frame.Size = UDim2.fromOffset(x, y), UDim2.fromOffset(w, h)
		wide, high = w, h
		if latest then
			card.Paint(saveOf(latest))
		end
	end
	function card.Paint(save: Rules.Save)
		local level = (save :: any)[side.Kind]
		local who = math.max(1, level)
		local def, after = levels[who], levels[level + 1]
		local skin = if side.Kind == "Dog" and level > 0 then LookRules.Skin(latest.Looks) else 0 -- o visual raro que ele está usando
		frame.BackgroundColor3 = Color3.fromHex(if skin > 0 then L.LookColors[skin - #levels + 1] else colors[who])
		picture.Image = AssetIds[if skin > 0 then "fera_" .. skin - #levels else side.Art .. who] or ""
		name.Text = UI.upper(if side.Kind == "Dog" and level > 0 then Rules.DogName(save.Name) or Locale.T(side.Name .. who) else Locale.T(side.Name .. who))
		say.Text = Locale.T(side.Say .. who)
		for n, dot in dots do
			dot.BackgroundColor3 = if n <= level then C.Action else C.White
			dot.BackgroundTransparency = if n <= level then 0 else 0.55
		end
		for _, row in rows do
			row.Fill((force(def, row.Key) or 0) / top(levels, row.Key), nil, if shown and had ~= level then 0.4 else nil)
		end
		local more = level > 0 and after ~= nil
		wheel.Visible, coming.Visible = more, more
		if more then
			shape.Image = AssetIds[side.Art .. level + 1] or ""
			coming.Text = Locale.T("GUARDS_NEXT", { name = Locale.T(side.Name .. level + 1) })
		end
		if pen then
			pen.Visible = level > 0
		end
		lay(more, pen ~= nil and level > 0)
		if after then
			local cash = tonumber(latest.Wallet) or 0
			PanelKit.Style(button, caption, if cash >= after.Price then "green" else "gray", Locale.T(if level > 0 then "GUARDS_SWAP" else side.Take) .. "  " .. PanelKit.Money(after.Price))
		else
			PanelKit.Style(button, caption, "gray", Locale.T("BASE_MAX"))
		end
		if shown and had ~= level then -- chegou alguém novo
			UI.popIn(picture)
			UI.pulse(frame, 0.02)
		end
		had, shown = level, true
	end
	return card
end

-- a lista de nomes, no lugar dos cartões: o primeiro devolve o nome de fábrica
local function buildNames(body: Instance, done: () -> ()): (Frame, (number, number, number) -> (), () -> ())
	local frame = UI.create("Frame", { Name = "Names", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false, ZIndex = 5, Parent = body })
	UI.label({ Name = "Pick", Position = UDim2.fromOffset(0, L.PickTop), Size = UDim2.new(1, 0, 0, 36), Text = Locale.T("GUARDS_PICK"), Font = UI.TitleFont, TextColor3 = C.Purple, StrokeThickness = 4, ZIndex = 6, Parent = frame })
	local buttons: { [number]: TextButton } = {}
	for n = 0, #H.Names do
		local button: TextButton, text: TextLabel
		button, text = UI.button({ Name = "Name" .. n, Radius = 14, ZIndex = 6, Parent = frame }, if n == 0 then Locale.T("GUARDS_FACTORY") else UI.upper(H.Names[n]), function()
			local remotes = ReplicatedStorage:FindFirstChild("Remotes")
			local remote = remotes and remotes:FindFirstChild("HomeGuards")
			if remote and n ~= saveOf(latest).Name then
				local called, ok = pcall(remote.InvokeServer, remote, "Name", n)
				if not called or not ok then
					PanelKit.Toast("BUY_ERROR", "bad")
					return
				end
				local guards = table.clone(saveOf(latest))
				guards.Name = n
				latest.Guards = guards -- o State confirma logo depois
			end
			done()
		end)
		UI.create("UITextSizeConstraint", { MaxTextSize = 30, Parent = text })
		buttons[n] = button
	end
	local function paint()
		local now = saveOf(latest).Name
		for n, button in buttons do
			button.BackgroundColor3 = if n == now then C.Action else Color3.fromHex(L.NameColors[n % #L.NameColors + 1])
		end
	end
	return frame, function(wide: number, high: number, cols: number)
		local lines = math.ceil((#H.Names + 1) / cols)
		local head = L.PickTop + 44
		local w, h = (wide - (cols - 1) * L.Gap) / cols, (high - head - (lines - 1) * L.Gap) / lines
		for n, button in buttons do
			button.Position = UDim2.fromOffset(n % cols * (w + L.Gap), head + n // cols * (h + L.Gap))
			button.Size = UDim2.fromOffset(w, h)
		end
	end, paint
end

-- a galeria dos visuais raros, no lugar dos cartões
local function buildLooks(body: Instance, back: () -> ()): (Frame, (number, number, number) -> (), () -> ())
	local frame = UI.create("Frame", { Name = "Looks", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = false, ZIndex = 5, Parent = body })
	UI.button({ Name = "Back", Size = UDim2.fromOffset(L.BackW, L.Bar - 8), BackgroundColor3 = C.Purple, Radius = 14, ZIndex = 6, Parent = frame }, Locale.T("LOOKS_BACK"), back)
	local head = UI.label({ Name = "Head", Position = UDim2.fromOffset(L.BackW + 10, 6), Text = Locale.T("LOOKS_TITLE"), Font = UI.TitleFont, TextColor3 = Color3.fromHex(L.Head), StrokeThickness = 4, ZIndex = 6, Parent = frame })
	PanelKit.Sticker(frame, "Jar", "biscoito_ouro", UDim2.new(1, -92, 0, (L.Bar - 8) / 2), 54, 6, -8)
	local count = UI.label({ Name = "Cookies", Position = UDim2.new(1, -62, 0, 4), Size = UDim2.fromOffset(62, 42), Text = "0", Font = UI.TitleFont, TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 4, ZIndex = 6, Parent = frame })
	local kinds = { "" }
	for _, look in H.Dog.Looks do
		table.insert(kinds, look.Kind)
	end

	-- pede ao servidor: o que já é da pessoa só veste; o que não é, compra. Um pedido por vez (o segundo toque viraria um "não deu" à toa)
	local asking = false
	local function pick(kind: string, card: Frame)
		if asking then
			return
		end
		local looks = LookRules.Clean(latest.Looks)
		local def = LookRules.Def(kind)
		local why: string? = nil
		if kind == looks.On then
			return
		elseif saveOf(latest).Dog == 0 then
			why = "LOOK_NODOG"
		elseif def and not looks.Own[kind] and looks.Cookies < def.Cookies then
			why = "LOOK_SHORT"
		else
			local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("HomeGuards", 10) :: any
			asking = true
			local called, ok, reason = pcall(function()
				return remote:InvokeServer("Look", kind)
			end)
			asking = false
			if not called or ok ~= true then
				why = if called and type(reason) == "string" then reason else "BUY_ERROR"
			end
		end
		if why then
			PanelKit.Toast(why, "bad")
			UI.shake(card)
			return
		end
		if not LookRules.Wear(looks, kind) then
			LookRules.Buy(looks, kind)
		end
		latest.Looks = looks -- o State confirma logo depois
		local stage = GuardPanel.Stage
		if shell and stage and stage() then
			shell.Close() -- ele está se transformando no quintal
		elseif repaint and card.Parent then -- (fechou o painel com o pedido no ar: não há o que mostrar)
			repaint()
			UI.popIn(card:FindFirstChild("Picture") :: GuiObject)
		end
	end

	local cards: { { Frame: Frame, Button: TextButton, Text: TextLabel, Whole: UDim2, Picture: ImageLabel, Coin: ImageLabel } } = {}
	for i, kind in kinds do
		local card = UI.create("Frame", { Name = "Look" .. i - 1, BackgroundColor3 = Color3.fromHex(L.LookColors[i]), ZIndex = 6, Parent = frame }, { UI.corner(16), UI.border(C.Ink, 3) })
		Toy.Image(card, "Glow", "kit_raios", { Position = UDim2.fromOffset(4, 4), Size = UDim2.new(1, -8, 1, -8), ImageTransparency = 0.72, ScaleType = Enum.ScaleType.Crop, ZIndex = 6 })
		local picture = Toy.Image(card, "Picture", if i == 1 then "cao_1" else "fera_" .. i - 1, { AnchorPoint = Vector2.new(0.5, 0), ScaleType = Enum.ScaleType.Fit, ZIndex = 7 })
		UI.label({
			Name = "Who", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -L.LookButton - 9), Size = UDim2.new(1, -14, 0, L.LookName), Text = Locale.T(if i == 1 then "LOOKS_USUAL" else "LOOK_" .. kind),
			Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 8, Parent = card,
		})
		local button, text = UI.button({
			Name = "Pick" .. i - 1, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -7), Size = UDim2.new(1, -14, 0, L.LookButton), BackgroundColor3 = C.Blue, Radius = 14, ZIndex = 8, Parent = card,
		}, "", function()
			pick(kind, card)
		end)
		local coin = PanelKit.Sticker(button, "Coin", "biscoito_ouro", UDim2.new(0.5, -34, 0.5, -2), 42, 9, -8)
		cards[i] = { Frame = card, Button = button, Text = text, Whole = text.Size, Picture = picture, Coin = coin }
	end

	local function paint()
		local looks, level = LookRules.Clean(latest.Looks), saveOf(latest).Dog
		count.Text = tostring(looks.Cookies)
		cards[1].Picture.Image = AssetIds["cao_" .. math.max(1, level)] or ""
		for i, card in cards do
			local kind = kinds[i]
			local def = LookRules.Def(kind)
			local own = def == nil or looks.Own[kind] == true
			local on = looks.On == kind
			local price = if def and not own then def.Cookies else 0
			PanelKit.Style(card.Button, card.Text, if on or level == 0 or (not own and looks.Cookies < price) then "gray" else "green", if on then Locale.T("LOOKS_ON") elseif own then Locale.T("LOOKS_WEAR") else tostring(price))
			-- o preço: o biscoito e o número do lado
			card.Coin.Visible = not own
			card.Text.Position, card.Text.Size = if own then UDim2.fromOffset(6, 3) else UDim2.new(0.5, -4, 0, 3), if own then card.Whole else UDim2.new(0, 70, card.Whole.Y.Scale, card.Whole.Y.Offset)
			card.Text.TextXAlignment = if own then Enum.TextXAlignment.Center else Enum.TextXAlignment.Left
		end
	end
	return frame, function(wide: number, high: number, cols: number)
		local lines = math.ceil(#cards / cols)
		local w, h = (wide - (cols - 1) * L.Gap) / cols, (high - L.Bar - (lines - 1) * L.Gap) / lines
		local size = h - L.LookButton - L.LookName - 16 + L.LookOver
		-- no meio do painel; em pé não cabe folga igual dos dois lados: fica no meio do que sobra entre o VOLTAR e o biscoito
		head.Size = UDim2.new(1, -L.BackW - 10 - (if cols < L.LookCols then L.JarW else L.BackW + 10), 0, 38)
		for i, card in cards do
			card.Frame.Position = UDim2.fromOffset((i - 1) % cols * (w + L.Gap), L.Bar + (i - 1) // cols * (h + L.Gap))
			card.Frame.Size = UDim2.fromOffset(w, h)
			card.Picture.Position, card.Picture.Size = UDim2.new(0.5, 0, 0, 3), UDim2.fromOffset(w - 12, size)
		end
	end, paint
end

function GuardPanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		latest = snapshot
		if shell and repaint then
			repaint()
		end
	end
end

function GuardPanel.Open(snapshot: any, view: string?)
	if type(snapshot) ~= "table" then
		return
	end
	latest = snapshot
	local panel = PanelKit.Shell({
		Name = "GuardPanel", Width = L.W, Height = L.H, TallHeight = L.TallH, Title = Locale.T("GUARDS_TITLE"), Theme = "caixa", HeaderColor = Color3.fromHex(L.Head),
		OnClose = function()
			shell, repaint = nil, nil
		end,
	})
	shell = panel
	local names: Frame, placeNames: (number, number, number) -> (), paintNames: () -> ()
	local looks: Frame, placeLooks: (number, number, number) -> (), paintLooks: () -> ()
	local cards: { Card } = {}
	local door: TextButton
	local score = UI.label({ Name = "Out", AnchorPoint = Vector2.new(0, 1), Size = UDim2.new(1, -20, 0, 26), Text = "", Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 6, Parent = panel.Body })
	local now = "Cards"
	local function turn(to: string) -- os cartões, a lista de nomes ou a galeria
		now = to
		names.Visible, looks.Visible = to == "Names", to == "Looks"
		score.Visible, door.Visible = to == "Cards" and saveOf(latest).Out > 0, to == "Cards"
		for _, card in cards do
			card.Frame.Visible = to == "Cards"
		end
		paintNames()
		paintLooks()
	end
	for i, side in SIDES do
		cards[i] = buildCard(panel.Body, side, function()
			turn("Names")
			UI.popIn(names)
		end)
	end
	-- a porta da galeria: o botão com a cara do primeiro visual raro saindo dele
	door = UI.button({ Name = "OpenLooks", AnchorPoint = Vector2.new(1, 1), Size = UDim2.fromOffset(L.LooksW, L.LooksH), BackgroundColor3 = C.Purple, Radius = 16, ZIndex = 8, Parent = panel.Body }, Locale.T("LOOKS_TITLE"), function()
		turn("Looks")
		UI.popIn(looks)
	end)
	local label = door:FindFirstChildOfClass("TextLabel") :: TextLabel
	label.Position, label.Size = UDim2.fromOffset(74, 3), label.Size - UDim2.fromOffset(68, 0)
	PanelKit.Sticker(door, "Face", "fera_1", UDim2.new(0, 38, 0.5, -7), 78, 9, -6)
	looks, placeLooks, paintLooks = buildLooks(panel.Body, function()
		turn("Cards")
	end)
	names, placeNames, paintNames = buildNames(panel.Body, function()
		turn("Cards")
		if repaint then
			repaint()
		end
		UI.pulse(cards[1].Frame, 0.02)
	end)
	local function place()
		local wide, high = panel.Room()
		local narrow = panel.Panel.Size.X.Offset < L.NarrowW
		-- no pé, o placar e a porta da galeria; com o celular em pé, um em cima do outro
		local tally = if saveOf(latest).Out > 0 then L.ScoreH else 0
		local foot = L.LooksH + 8 + (if narrow then tally else 0)
		door.Position = if narrow then UDim2.new(0.5, L.LooksW / 2, 1, 2) else UDim2.fromScale(1, 1) + UDim2.fromOffset(0, 2)
		score.Position = if narrow then UDim2.new(0, 10, 1, -L.LooksH - 3) else UDim2.new(0, 10, 1, -L.LooksH / 2 + 15)
		score.Size = UDim2.new(1, if narrow then -20 else -L.LooksW - 30, 0, 26)
		if narrow then
			local h = (high - foot - L.Gap) / 2
			for i, card in cards do
				card.Place(0, (i - 1) * (h + L.Gap), wide, h)
			end
		else
			local w = (wide - L.Gap) / 2
			for i, card in cards do
				card.Place((i - 1) * (w + L.Gap), 0, w, high - foot)
			end
		end
		placeNames(wide, high, if narrow then 3 else 5)
		placeLooks(wide, high, if narrow then L.LookTall else L.LookCols)
	end
	repaint = function()
		local save = saveOf(latest)
		score.Text = Locale.T("GUARDS_OUT", { n = save.Out })
		score.Visible = save.Out > 0 and now == "Cards"
		place()
		paintNames()
		paintLooks()
	end
	turn(if view == "Looks" then "Looks" else "Cards")
	panel.Fitted.Event:Connect(place);
	(repaint :: () -> ())()
end

return GuardPanel
