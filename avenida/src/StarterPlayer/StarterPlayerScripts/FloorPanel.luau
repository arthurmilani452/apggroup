--[[
	FloorPanel (ModuleScript em StarterPlayer > StarterPlayerScripts): a janela do elevador (Shared/FloorBook), como o painel de um prédio de verdade: os andares da base de cima
	para baixo e, no fim, o salão. Cada um com o desenho e a cor do minério, o nome e quanto o monte dele está cheio. Um toque leva; o andar em que a pessoa está fica apagado.
	Só mostra: quanto está cheio sai do atributo Floors do terreno, e quem leva é o servidor.
	  FloorPanel.Open({ Plot = o terreno, Top = o andar mais alto, At = onde a pessoa está (1 = o salão), Go = fn(andar) })
	  FloorPanel.Shown() -> boolean / FloorPanel.Close()
	  FloorPanel.Badge(pai, andar, lado, z) -> Frame     o desenho do minério: pedras, barras ou gemas (o mesmo jeito do monte)
	No celular deitado cabem os oito sem rolar: até quatro numa coluna; mais que isso, em duas.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local FloorRooms = require(Shared:WaitForChild("FloorRooms"))
local LevelBook = require(Shared:WaitForChild("LevelBook"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("FloorRules"))
local Bits = require(script.Parent:WaitForChild("PanelBits"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local FloorPanel = {}

local C = UI.Colors
local MIDDLE = Vector2.new(0.5, 0.5)
local HALL = Color3.fromHex("#C9A66B") -- o salão: a madeira clara da casa

-- em pixels da tela de referência (1280 x 720). Row = a altura do botão: no celular 844 x 390 (escala 0,55) dá 48 px, e o dedo pede 44
local K = { One = 560, Two = 900, NarrowW = 700, Row = 88, Gap = 12, Head = 92, Badge = 64, Name = 34, Bar = 30, Note = 26, MaxH = 640 }

local shell: PanelKit.PanelShell? = nil

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

function FloorPanel.Shown(): boolean
	return shell ~= nil
end

function FloorPanel.Close()
	if shell then
		shell.Close()
	end
end

function FloorPanel.Badge(parent: Instance, floor: number, side: number, z: number): Frame
	local tone = LevelBook.Ores[floor].Tone
	local host = UI.create("Frame", { Name = "Ore", AnchorPoint = MIDDLE, Size = UDim2.fromOffset(side, side), BackgroundColor3 = rgb(tone[3]):Lerp(C.Ink, 0.45), Skin = false, ZIndex = z, Parent = parent }, { UI.corner(math.floor(side * 0.26)), UI.border(C.Ink, 3) })
	-- { x, y, largura, altura, qual tom, giro, redondo }, em partes do lado
	local kind = FloorRooms.Kind(floor)
	local list: { { any } } = if kind == "Bar"
		then { { 0.31, 0.66, 0.4, 0.26, 1, 0, 0.2 }, { 0.71, 0.66, 0.4, 0.26, 1, 0, 0.2 }, { 0.51, 0.39, 0.4, 0.26, 1, 0, 0.2 }, { 0.31, 0.61, 0.28, 0.07, 2, 0, 0.5 }, { 0.71, 0.61, 0.28, 0.07, 2, 0, 0.5 }, { 0.51, 0.34, 0.28, 0.07, 2, 0, 0.5 } }
		elseif kind == "Gem" then { { 0.5, 0.52, 0.5, 0.5, 1, 45, 0.16 }, { 0.5, 0.52, 0.32, 0.32, 2, 45, 0.16 } }
		else { { 0.34, 0.64, 0.44, 0.4, 1, 0, 0.5 }, { 0.69, 0.67, 0.38, 0.34, 3, 0, 0.5 }, { 0.54, 0.4, 0.38, 0.34, 2, 0, 0.5 } }
	for i, row in list do
		local wide, tall = side * row[3], side * row[4]
		local one = UI.create("Frame", {
			Name = "Bit" .. i, AnchorPoint = MIDDLE, Position = UDim2.fromScale(row[1], row[2]), Size = UDim2.fromOffset(wide, tall), Rotation = row[6], BackgroundColor3 = rgb(tone[row[5]]), BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = host,
		}, { UI.corner(math.floor(math.min(wide, tall) * row[7])) })
		if row[5] ~= 2 or kind == "Stone" then
			UI.border(C.Ink, 2).Parent = one
		end
	end
	return host
end

-- os andares, na ordem dos botões do elevador: o mais alto primeiro
local function order(top: number): { number }
	local list = {}
	for floor = top, 1, -1 do
		table.insert(list, floor)
	end
	return list
end

function FloorPanel.Open(ask: { Plot: Instance, Top: number, At: number, Go: (number) -> () })
	local list = order(ask.Top)
	local columns = if #list > 4 then 2 else 1
	local lines = math.ceil(#list / columns)
	local alive = true
	local panel = PanelKit.Shell({
		Name = "FloorPanel", Width = if columns == 2 then K.Two else K.One, Height = math.min(K.MaxH, K.Head + lines * (K.Row + K.Gap)), TallHeight = K.Head + #list * (K.Row + K.Gap),
		Title = Locale.T("LIFT_TITLE"), Color = Color3.fromHex("#7A6BE8"), Icon = Bits.Icon("base", "casa"),
		OnClose = function()
			shell, alive = nil, false
		end,
	})
	shell = panel
	local rows: { any } = {}
	for i, floor in list do
		local here = floor == ask.At
		local tone = if floor > 1 then rgb(LevelBook.Ores[floor].Tone[1]) else HALL
		local card = Toy.Card(panel.Body, { Name = if i == 1 and not here or (i == 2 and list[1] == ask.At) then "Primary" else "Floor" .. floor, ZIndex = 6 }, if here then "Noite" else tone:Lerp(C.Ink, 0.12), function()
			if not here then
				PanelKit.CloseCurrent()
				ask.Go(floor)
			end
		end)
		card:SetAttribute("Floor", floor)
		if here then
			card:SetAttribute("PressSound", "UiDeny")
		end
		local badge: GuiObject
		if floor > 1 then
			badge = FloorPanel.Badge(card, floor, K.Badge, 3)
		else
			badge = PanelKit.Sticker(card, "Hall", Bits.Icon("base", "casa"), UDim2.new(), K.Badge + 8, 3, -5)
		end
		local name = Bits.Text(card, "FloorName", if floor > 1 then Locale.T("ORE_" .. LevelBook.Ores[floor].Id) else Locale.T("LIFT_HALL"), K.Name, { 0, 0, 10, K.Name }, { StrokeThickness = 4, ZIndex = 4 })
		local tube, fill, label
		if floor > 1 then
			tube, fill, label = Toy.Tube(card, { Name = "Full", Size = UDim2.fromOffset(200, K.Bar), ZIndex = 3 }, tone:Lerp(C.White, 0.12), "")
		end
		local note = if here then Bits.Text(card, "Here", Locale.T("LIFT_HERE"), K.Note, { 0, 0, 10, K.Note }, { Font = UI.NumberFont, StrokeThickness = 2.5, TextColor3 = C.Action, TextXAlignment = Enum.TextXAlignment.Right, ZIndex = 4 }) else nil
		table.insert(rows, { Floor = floor, Card = card, Badge = badge, Name = name, Tube = tube, Fill = fill, Label = label, Note = note })
	end

	local function place()
		local w, h = panel.Room()
		local wide = if panel.Panel.Size.X.Offset < K.NarrowW then 1 else columns
		local count = math.ceil(#list / wide)
		local tall = math.min(K.Row, math.floor((h - 8 - (count - 1) * K.Gap) / count))
		local cell = math.floor((w - (wide - 1) * K.Gap) / wide)
		for i, row in rows do
			local col, line = (i - 1) // count, (i - 1) % count
			row.Card.Position, row.Card.Size = UDim2.fromOffset(col * (cell + K.Gap), 4 + line * (tall + K.Gap)), UDim2.fromOffset(cell, tall)
			row.Badge.Position = UDim2.fromOffset(14 + K.Badge / 2, math.floor(tall / 2) - 2)
			local x = 14 + K.Badge + 16
			local mid = math.floor(tall / 2) - 3
			local long = cell - x - 16
			local called = if row.Note then math.min(math.ceil(Bits.Wide(row.Name.Text, K.Name)) + 10, math.floor(long * 0.55)) else long -- o nome; o recado fica com o resto da linha
			if row.Tube then
				row.Name.Position, row.Name.Size = UDim2.fromOffset(x, mid - K.Name - 1), UDim2.fromOffset(called, K.Name)
				row.Tube.Position, row.Tube.Size = UDim2.fromOffset(x, mid + 3), UDim2.fromOffset(long, K.Bar)
			else
				row.Name.Position, row.Name.Size = UDim2.fromOffset(x, mid - K.Name / 2), UDim2.fromOffset(called, K.Name)
			end
			if row.Note then
				row.Note.Position, row.Note.Size = UDim2.fromOffset(x + called, if row.Tube then mid - K.Name + 3 else mid - K.Note / 2), UDim2.fromOffset(long - called, K.Note)
			end
		end
	end
	local function fillUp()
		local save, now = Rules.Decode(ask.Plot:GetAttribute("Floors")), Workspace:GetServerTimeNow()
		for _, row in rows do
			if row.Fill then
				local fill = Rules.Fill(save, row.Floor, now)
				local size = Rules.Size(fill)
				row.Fill(fill)
				row.Label.Text = if size == 0 then Locale.T("FLOOR_EMPTY_TAG") elseif size == 5 then Locale.T("FLOOR_FULL_TAG") else math.floor(fill * 100) .. "%"
			end
		end
	end
	place()
	fillUp()
	panel.Fitted.Event:Connect(place)
	UI.queue((function()
		local cards = {}
		for _, row in rows do
			table.insert(cards, row.Card)
		end
		return cards
	end)())
	task.spawn(function()
		while alive do
			task.wait(1)
			if alive then
				fillUp()
			end
		end
	end)
end

return FloorPanel
