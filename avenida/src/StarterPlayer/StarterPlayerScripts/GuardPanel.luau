--[[
	GuardPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	GUARDAS DA CASA (Config.HomeGuards): um cartão para o cachorro do quintal e outro para o segurança do salão. Cada um mostra quem mora ali (ou o
	primeiro, para quem ainda não tem ninguém), a força dele em barrinhas, o vulto do próximo e o botão com o preço. O nome do cachorro se escolhe numa
	lista pronta. Comprou o cachorro: o painel fecha, para a pessoa ver a caixa chegar no quintal (HomeDogs).
	Quem confere é o servidor (Buy "Dog" e "Guard", as regras no PurchaseRules; Remotes.HomeGuards "Name").
	  GuardPanel.Open(snapshot)
	  GuardPanel.Update(snapshot)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("HomeGuardRules"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local GuardPanel = {}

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
		if PanelKit.Buy(button, side.Kind, nil, latest) and shell and side.Kind == "Dog" then
			shell.Close() -- a caixa está caindo no quintal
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
		frame.BackgroundColor3 = Color3.fromHex(colors[who])
		picture.Image = AssetIds[side.Art .. who] or ""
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

function GuardPanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		latest = snapshot
		if shell and repaint then
			repaint()
		end
	end
end

function GuardPanel.Open(snapshot: any)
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
	local cards: { Card } = {}
	local score = UI.label({ Name = "Out", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 2), Size = UDim2.new(1, -20, 0, 26), Text = "", Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = 6, Parent = panel.Body })
	local function turn(naming: boolean) -- os cartões ou a lista de nomes
		names.Visible = naming
		score.Visible = not naming and saveOf(latest).Out > 0
		for _, card in cards do
			card.Frame.Visible = not naming
		end
		paintNames()
	end
	for i, side in SIDES do
		cards[i] = buildCard(panel.Body, side, function()
			turn(true)
			UI.popIn(names)
		end)
	end
	names, placeNames, paintNames = buildNames(panel.Body, function()
		turn(false)
		if repaint then
			repaint()
		end
		UI.pulse(cards[1].Frame, 0.02)
	end)
	local function place()
		local wide, high = panel.Room()
		local narrow = panel.Panel.Size.X.Offset < L.NarrowW
		local foot = if saveOf(latest).Out > 0 then 30 else 0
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
	end
	repaint = function()
		local save = saveOf(latest)
		score.Text = Locale.T("GUARDS_OUT", { n = save.Out })
		score.Visible = save.Out > 0 and not names.Visible
		place()
		paintNames()
	end
	turn(false)
	panel.Fitted.Event:Connect(place);
	(repaint :: () -> ())()
end

return GuardPanel
