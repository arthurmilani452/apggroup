--[[
	RebirthPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A FICHA LIMPA (Config.Rebirth), o renascer: a ficha da pessoa na delegacia. A foto com a fila das cinco peças de ouro; o que vai embora
	(riscado de caneta), o que fica com ela (conferido) e o que ela ganha. Embaixo, ou o que ainda falta na base, ou a barra de carimbar: tem que
	segurar Config.Rebirth.Hold segundos, e soltar antes desiste. Quem confere tudo e troca o save é o servidor (Game/Rebirth).
	  RebirthPanel.Button(shell, atual)       o carimbo redondo no telhado do painel da BASE; `atual()` devolve o State de agora
	  RebirthPanel.Open(snapshot)
	  RebirthPanel.Update(snapshot)
	  RebirthPanel.Hold(apertou: boolean)     encostou ou soltou o dedo da barra
	  RebirthPanel.Picture(parent, n, props): ImageLabel   a figurinha da peça n (1 a 5) ou do carimbo (6), uma parte da toy_ouros
]]

local ContextActionService = game:GetService("ContextActionService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("RebirthRules"))
local TrophyRules = require(Shared:WaitForChild("TrophyRules"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ShelfPanel = require(script.Parent:WaitForChild("ShelfPanel"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local RebirthPanel = {}

local C = UI.Colors
local R = Config.Rebirth
local L = Config.UI.Rebirth
local STAMP = #R.Pieces + 1 -- o quadro do carimbo na toy_ouros
local ACTION = "AvenidaRebirthHold"

local function rgb(text: string): Color3
	return Color3.fromHex(text)
end
local INK, PAPER = rgb("#2B2233"), rgb("#FFF6DC")
local RED, GREEN, GOLD = rgb("#E8323C"), rgb("#2FA84F"), rgb("#FFC53D")
local SHADOW = rgb("#5B4A66") -- a peça que ainda não é dela
local WALL, WALL_LINE = rgb("#C9D6E8"), rgb("#93A5C2") -- a parede de medir altura

-- { qual, ícone }: o que o RebirthRules.Reset leva, e o que ele não toca
local LOSE = { { "Money", "malote" }, { "House", "casa" }, { "Fence", "cercado" }, { "Farm", "farm" }, { "Pistons", "pistao_ferro" }, { "Weapons", "taco_madeira" } }
local KEEP = { { "Shelf", "" }, { "Treadmill", "esteira" }, { "Robux", "loja" }, { "Missions", "celular" }, { "Ranking", "kit_i_estrela" } }
local STEP_ICON = { House = "casa", Fence = "cercado", Farm = "farm", Wallet = "malote" }

local latest: any = nil
local repaint: (() -> ())? = nil
local grip: ((boolean) -> ())? = nil

local function times(count: number): string
	local n = 1 + R.Bonus * count
	local text = string.gsub(string.gsub(string.format("%.2f", n), "0+$", ""), "%.$", "")
	return if Locale.Language() == "pt" then (string.gsub(text, "%.", ",")) else text
end

function RebirthPanel.Picture(parent: Instance, n: number, props: { [string]: any }): ImageLabel
	local label = Toy.Image(parent, "Picture", "toy_ouros", props)
	label.ScaleType = Enum.ScaleType.Fit
	label.ImageRectSize = Vector2.new(L.Cell, L.Cell)
	label.ImageRectOffset = Vector2.new((n - 1) % 3 * L.Cell, (n - 1) // 3 * L.Cell)
	return label
end

-- a placa dourada com os raios: sem o corte da PanelKit.Plate, que deixa as quinas escuras em cima do papel claro
local function golden(parent: Instance, name: string, props: { [string]: any }): Frame
	local plate = PanelKit.Plate(parent, name, GOLD, props)
	plate.ClipsDescendants = false
	return plate
end

-- escrito à mão, de caneta
local function hand(parent: Instance, name: string, text: string, color: Color3, max: number, props: { [string]: any }): TextLabel
	props.Name, props.Text, props.TextColor3, props.Parent = name, text, color, parent
	props.Font, props.TextScaled, props.BackgroundTransparency = Enum.Font.PermanentMarker, true, 1
	return UI.create("TextLabel", props, { UI.create("UITextSizeConstraint", { MaxTextSize = max }) })
end

-- um risco de caneta, que nasce da esquerda para a direita
local function pen(parent: Instance, center: UDim2, long: number, thick: number, turn: number, color: Color3, z: number, wait: number?)
	local line = UI.create("Frame", {
		Name = "Pen", AnchorPoint = Vector2.new(0.5, 0.5), Position = center, Size = UDim2.fromOffset(long, thick), Rotation = turn, BackgroundColor3 = color, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = parent,
	}, { UI.corner(99) })
	if wait and not UI.lessMotion() then
		line.Size = UDim2.fromOffset(0, thick)
		task.delay(wait, function()
			if line.Parent then
				TweenService:Create(line, TweenInfo.new(0.13, Enum.EasingStyle.Quad), { Size = UDim2.fromOffset(long, thick) }):Play()
			end
		end)
	end
end

-- a fita colorida com o nome da parte
local function tape(parent: Instance, text: string, color: Color3, wide: number): Frame
	local strip = UI.create("Frame", {
		Name = "Tape", Position = UDim2.fromOffset(14, -15), Size = UDim2.fromOffset(wide, 32), Rotation = -1.6, BackgroundColor3 = color, BorderSizePixel = 0, Skin = false, ZIndex = 8, Parent = parent,
	}, { UI.corner(7), UI.border(INK, 3) })
	UI.label({ Name = "Title", Position = UDim2.fromOffset(8, 3), Size = UDim2.new(1, -16, 1, -6), Text = text, Font = UI.TitleFont, StrokeThickness = 2.5, ZIndex = 8, Parent = strip })
	return strip
end

-- uma fila de coisas num cartão branco: riscadas (vai embora) ou conferidas (fica)
local function group(parent: Instance, name: string, title: string, color: Color3, list: { { string } }, lose: boolean): (Frame, (number) -> ())
	local card = UI.create("Frame", { Name = name, BackgroundTransparency = 1, ZIndex = 5, Parent = parent })
	Toy.Plate(card, color, 0.42)
	tape(card, title, color, if lose then 176 else 200)
	local cells = {}
	for i, one in list do
		local cell = UI.create("Frame", { Name = one[1], BackgroundTransparency = 1, ZIndex = 6, Parent = card })
		local at, size = UDim2.new(0.5, 0, 0, L.Icon / 2), L.Icon
		local icon: ImageLabel
		if one[1] == "Shelf" then -- a melhor relíquia que ela tem
			local best = TrophyRules.Top(latest.Trophies, 1)[1]
			icon = ShelfPanel.Picture(cell, if best then best.Trophy else TrophyRules.List[1], { AnchorPoint = Vector2.new(0.5, 0.5), Position = at, Size = UDim2.fromOffset(size, size), ZIndex = 6 })
		else
			icon = PanelKit.Sticker(cell, "Icon", one[2], at, size, 6, (i * 37) % 9 - 4)
		end
		hand(cell, "Name", Locale.T("REBIRTH_ITEM_" .. one[1]), INK, 24, { AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.new(1, 0, 0, 27), ZIndex = 7 })
		local wait = 0.25 + (i + (if lose then 0 else #LOSE)) * L.Step
		if lose then
			icon.ImageTransparency = 0.25
			pen(cell, at, size * 1.05, 7, -24, RED, 9, wait)
			pen(cell, at + UDim2.fromOffset(3, 2), size * 0.92, 7, 31, RED, 9, wait + 0.08)
		else
			pen(cell, at + UDim2.fromOffset(size * 0.3, size * 0.32), 17, 7, 48, GREEN, 9, wait)
			pen(cell, at + UDim2.fromOffset(size * 0.3 + 17, size * 0.32 - 7), 36, 7, -52, GREEN, 9, wait + 0.08)
		end
		cells[i] = cell
	end
	return card, function(wide: number)
		local slot = (wide - 20) / #cells
		for i, cell in cells do
			cell.Position, cell.Size = UDim2.new(0, 10 + (i - 1) * slot, 0, 21), UDim2.new(0, slot, 1, -29)
		end
	end
end

-- a foto da delegacia: a parede de medir altura, o rosto dela, a moldura e o pino
local function mugshot(parent: Instance, count: number): Frame
	local player = Players.LocalPlayer
	local photo = UI.create("Frame", { Name = "Photo", Size = UDim2.fromOffset(L.Photo, L.PhotoH), Rotation = -2.5, BackgroundTransparency = 1, ZIndex = 5, Parent = parent })
	local window = UI.create("Frame", { Name = "Wall", Position = UDim2.fromScale(0.09, 0.07), Size = UDim2.fromScale(0.82, 0.55), BackgroundColor3 = WALL, BorderSizePixel = 0, ClipsDescendants = true, Skin = false, ZIndex = 5, Parent = photo })
	for i = 1, 6 do
		UI.create("Frame", { Name = "Mark", Position = UDim2.fromScale(0, i / 6 - 0.06), Size = UDim2.new(1, 0, 0, if i % 2 == 0 then 4 else 2), BackgroundColor3 = WALL_LINE, BorderSizePixel = 0, Skin = false, ZIndex = 5, Parent = window })
	end
	UI.create("ImageLabel", {
		Name = "Face", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 2), Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit, ZIndex = 6, Parent = window,
		Image = if player and player.UserId > 0 then "rbxthumb://type=AvatarBust&id=" .. player.UserId .. "&w=150&h=150" else "",
	})
	Toy.Image(photo, "Frame", "toy_foto", { Size = UDim2.fromScale(1, 1), ZIndex = 7, ImageColor3 = if count >= R.Max then rgb("#FFE08A") else C.White })
	if not AssetIds.toy_foto then
		UI.create("Frame", { Name = "Plain", Size = UDim2.fromScale(1, 1), BackgroundColor3 = C.White, Skin = false, ZIndex = 4, Parent = photo }, { UI.corner(10), UI.border(INK, 3) })
	end
	hand(photo, "Who", if player then player.DisplayName else "", INK, 32, { Position = UDim2.fromScale(0.1, 0.66), Size = UDim2.new(0.8, 0, 0, 38), ZIndex = 8 })
	hand(photo, "Crime", Locale.T("REBIRTH_CRIME_" .. count + 1), RED, 24, { Position = UDim2.new(0.07, 0, 0.66, 38), Size = UDim2.new(0.86, 0, 0, 28), Rotation = -1, ZIndex = 8 })
	Toy.Image(photo, "Pin", "toy_pino", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.66, 0.02), Size = UDim2.fromOffset(34, 34), ImageColor3 = rgb("#FF5A5F"), ZIndex = 9 })
	return photo
end

local function ask(step: string): (boolean, string?, number?)
	local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Rebirth", 20) :: any
	local fine, ok, why, count = pcall(function()
		return remote:InvokeServer(step)
	end)
	if not fine then
		return false, "REBIRTH_NOT_NOW"
	end
	return ok == true, why, count
end

function RebirthPanel.Button(shell: PanelKit.PanelShell, current: () -> any)
	local size = 84
	local button = UI.button({
		Name = "Rebirth", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(size, size), BackgroundColor3 = GOLD, Radius = 99, Skin = false, ZIndex = 9, Parent = shell.Panel,
	}, if AssetIds.toy_ouros then "" else "171", function()
		RebirthPanel.Open(current())
	end)
	RebirthPanel.Picture(button, STAMP, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 2, 0.5, -7), Size = UDim2.fromOffset(size * 1.02, size * 1.02), Rotation = -12, ZIndex = 10 })
	local paper = UI.create("Frame", {
		Name = "Paper", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 1, -20), Size = UDim2.fromOffset(134, 32), Rotation = -4, BackgroundColor3 = PAPER, BorderSizePixel = 0, Skin = false, ZIndex = 11, Parent = button,
	}, { UI.corner(6), UI.border(INK, 2.5) })
	hand(paper, "Text", Locale.T("REBIRTH_TITLE"), RED, 24, { Position = UDim2.fromOffset(6, 2), Size = UDim2.new(1, -12, 1, -4), ZIndex = 12 })
	local function place()
		local k = math.max(shell.Panel.Size.X.Offset / 1200, 0.62)
		button.Position = UDim2.fromOffset(104 * k - (1 - k) * 16, 78 * k) -- em pé, um tico para fora: o nome do painel fica livre
	end
	place()
	shell.Fitted.Event:Connect(place)
	if Rules.Check(current()) then -- já dá para limpar: o carimbo chama
		task.spawn(function()
			while button.Parent and not UI.lessMotion() do
				UI.pulse(button, 0.09)
				task.wait(1.4)
			end
		end)
	end
end

-- o carimbo bate na ficha, sobe, e a peça de ouro aparece. A ficha treme uma vez só
local function party(shell: PanelKit.PanelShell, count: number, alive: () -> boolean)
	local body, calm = shell.Body, UI.lessMotion()
	local mark = UI.create("Frame", {
		Name = "Ink", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.52), Size = UDim2.fromOffset(520, 128), Rotation = -8, BackgroundTransparency = 1, Visible = false, ZIndex = 20, Parent = body,
	}, { UI.corner(20), UI.border(RED, 9) })
	UI.create("Frame", { Name = "Inner", Position = UDim2.fromOffset(12, 12), Size = UDim2.new(1, -24, 1, -24), BackgroundTransparency = 1, Skin = false, ZIndex = 20, Parent = mark }, { UI.corner(12), UI.border(RED, 3) })
	UI.create("TextLabel", { Name = "Text", Position = UDim2.fromOffset(24, 22), Size = UDim2.new(1, -48, 1, -44), BackgroundTransparency = 1, Font = UI.TitleFont, Text = Locale.T("REBIRTH_TITLE"), TextColor3 = RED, TextScaled = true, ZIndex = 20, Parent = mark })
	local function thump()
		mark.Visible = true
		UISound.Play("Hit_Guard")
	end
	if calm then
		thump()
		task.wait(0.7)
	else
		local stamp = RebirthPanel.Picture(body, STAMP, { AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 30, -0.35, 0), Size = UDim2.fromOffset(330, 330), ZIndex = 24 })
		TweenService:Create(stamp, TweenInfo.new(0.2, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.new(0.5, 10, 0.68, 0) }):Play()
		task.wait(0.2)
		if not alive() then
			return
		end
		thump()
		for i = 0, 11 do -- a poeira do baque, para os dois lados
			local side = if i % 2 == 0 then 1 else -1
			local puff = UI.create("Frame", {
				Name = "Puff", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, side * 150, 0.62, 0), Size = UDim2.fromOffset(26, 26), BackgroundColor3 = C.White, BorderSizePixel = 0, Skin = false, ZIndex = 23, Parent = body,
			}, { UI.corner(99) })
			local far, high, big = 60 + i * 17, (i * 29) % 90 - 40, 34 + (i * 13) % 30
			TweenService:Create(puff, TweenInfo.new(0.5, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = puff.Position + UDim2.fromOffset(side * far, high), Size = UDim2.fromOffset(big, big), BackgroundTransparency = 1 }):Play()
		end
		local home = shell.Panel.Position
		for i = 5, 1, -1 do
			shell.Panel.Position = home + UDim2.fromOffset((if i % 2 == 0 then 1 else -1) * i * 2, i * 2)
			task.wait(0.03)
		end
		shell.Panel.Position = home
		TweenService:Create(stamp, TweenInfo.new(0.32, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.new(0.5, 60, -0.4, 0), Rotation = 14 }):Play()
		task.wait(0.75)
	end
	if not alive() then
		return
	end
	-- o prêmio, na folha inteira
	local prize = golden(body, "Prize", { Position = UDim2.fromOffset(-4, -4), Size = UDim2.new(1, 8, 1, 8), Radius = 22, ZIndex = 30 })
	local _, high = shell.Room()
	local size = math.min(300, high * 0.52)
	local picture = RebirthPanel.Picture(prize, count, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.33), Size = UDim2.fromOffset(size, size), ZIndex = 32 })
	UI.label({ Name = "Piece", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.62), Size = UDim2.new(1, -30, 0, 58), Text = Locale.T(if count >= R.Max then "REBIRTH_LEGEND" else "REBIRTH_PIECE_" .. count), Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 32, Parent = prize })
	UI.label({ Name = "Times", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0.62, 58), Size = UDim2.new(1, -30, 0, 46), Text = Locale.T("REBIRTH_TIMES", { n = times(count) }), Font = UI.TitleFont, TextColor3 = C.Gain, StrokeThickness = 4, ZIndex = 32, Parent = prize })
	hand(prize, "Again", Locale.T("REBIRTH_AGAIN"), INK, 30, { AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0.62, 106), Size = UDim2.new(1, -30, 0, 34), ZIndex = 32 })
	UISound.Play("UiBuy")
	if not calm then
		UI.popIn(picture)
		Juice.Confetti(shell.Panel.Parent.Parent, 60, { GOLD, rgb("#FFE58A"), C.White, rgb("#D68A1C") })
	end
	task.wait(if calm then 2 else 2.6)
	if alive() then
		shell.Close()
	end
end

function RebirthPanel.Hold(down: boolean)
	if grip then
		grip(down)
	end
end

function RebirthPanel.Update(snapshot: any)
	if type(snapshot) == "table" then
		latest = snapshot
		if repaint then
			repaint()
		end
	end
end

function RebirthPanel.Open(snapshot: any)
	if type(snapshot) ~= "table" or type(snapshot.Rebirth) ~= "table" then
		return
	end
	latest = snapshot
	local open, busy = true, false
	local conns: { RBXScriptConnection } = {}
	local shell: PanelKit.PanelShell
	shell = PanelKit.Shell({
		Name = "RebirthPanel", Width = L.W, Height = L.H, TallHeight = L.TallH, Title = Locale.T("REBIRTH_TITLE"), Theme = "ficha",
		OnClose = function()
			open, repaint, grip = false, nil, nil
			ContextActionService:UnbindAction(ACTION)
			for _, c in conns do
				c:Disconnect()
			end
		end,
	})
	local body = shell.Body
	local function alive(): boolean
		return open and shell.Panel.Parent ~= nil
	end
	local count = Rules.Count(snapshot)
	local legend = count >= R.Max
	local nextPiece = math.min(count + 1, R.Max)

	-- a foto e a fila das peças
	local file = hand(body, "File", Locale.T("REBIRTH_FILE"), INK, 28, { TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 5 })
	local photo = mugshot(body, count)
	local slots: { Frame } = {}
	for i = 1, R.Max do
		local mine = i <= count
		local slot = UI.create("Frame", { Name = "Slot" .. i, Size = UDim2.fromOffset(L.Slot, L.Slot), BackgroundColor3 = if mine then GOLD else C.White, Skin = false, ZIndex = 5, Parent = body }, { UI.corner(12), UI.border(INK, 2.5) })
		local picture = RebirthPanel.Picture(slot, i, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.new(1, -4, 1, -4), ZIndex = 6 })
		if not mine then
			picture.ImageColor3, picture.ImageTransparency = SHADOW, if i == nextPiece then 0 else 0.55
		end
		if i == nextPiece and not legend then -- a caneta marcou a próxima
			Toy.Image(slot, "Ring", "toy_rabisco", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(L.Slot * 1.62, L.Slot * 1.4), Rotation = -8, ZIndex = 9 })
		end
		slots[i] = slot
	end

	local lose, spreadLose = group(body, "Lose", Locale.T("REBIRTH_LOSE"), RED, LOSE, true)
	local keep, spreadKeep = group(body, "Keep", Locale.T("REBIRTH_KEEP"), GREEN, KEEP, false)
	lose.Visible, keep.Visible = not legend, not legend

	-- o que ganha: a peça grande, por cima da beirada
	local gain = UI.create("Frame", { Name = "Gain", BackgroundTransparency = 1, ZIndex = 5, Parent = body })
	golden(gain, "Gold", { Size = UDim2.fromScale(1, 1), Radius = 18, ZIndex = 5 })
	if not legend then
		tape(gain, Locale.T("REBIRTH_GAIN"), rgb("#8A4BFF"), 164)
	end
	local big = RebirthPanel.Picture(gain, nextPiece, { AnchorPoint = Vector2.new(0.5, 0.5), ZIndex = 9 })
	local title = UI.label({ Name = "Piece", Text = Locale.T(if legend then "REBIRTH_LEGEND" else "REBIRTH_PIECE_" .. nextPiece), Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 9, Parent = gain })
	local more = UI.label({ Name = "Times", Text = Locale.T("REBIRTH_TIMES", { n = times(nextPiece) }), Font = UI.TitleFont, TextColor3 = C.Gain, StrokeThickness = 4, ZIndex = 9, Parent = gain })
	local sub = hand(gain, "Forever", Locale.T(if legend then "REBIRTH_LEGEND_SUB" else "REBIRTH_FOREVER"), INK, 25, { TextWrapped = legend, ZIndex = 9 })

	-- embaixo: o que falta na base, ou a taxa e a barra de carimbar
	local foot = UI.create("Frame", { Name = "Foot", AnchorPoint = Vector2.new(0, 1), Position = UDim2.fromScale(0, 1), BackgroundTransparency = 1, Visible = not legend, ZIndex = 5, Parent = body })
	local note = hand(foot, "Note", "", INK, 28, { TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 6 })
	local chips: { { Frame: Frame, Text: TextLabel, Tint: (Color3) -> (), Wide: number } } = {}
	for i, step in Rules.Steps(snapshot) do
		local chip = UI.create("Frame", { Name = step.Kind, BackgroundTransparency = 1, ZIndex = 6, Parent = foot })
		local tint = Toy.Plate(chip, RED, 0.4)
		PanelKit.Sticker(chip, "Icon", STEP_ICON[step.Kind], UDim2.new(0, 31, 0.5, 0), 46, 7)
		local text = UI.label({ Name = "Text", Position = UDim2.fromOffset(56, 10), Size = UDim2.new(1, -66, 1, -20), Text = "", Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 7, Parent = chip })
		chips[i] = { Frame = chip, Text = text, Tint = tint, Wide = if step.Kind == "Wallet" then 2 else 1 }
	end
	local bar, fill = Toy.Bar(foot, { Name = "Bar", Size = UDim2.fromOffset(400, 70), ZIndex = 6 }, GOLD, RED)
	local word = UI.label({ Name = "Word", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 26, 0.5, -6), Size = UDim2.new(1, -120, 0, 34), Text = Locale.T("REBIRTH_PRESS"), Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 12, Parent = bar })
	local REST = UDim2.new(0, 44, 0.5, -12)
	local tool = RebirthPanel.Picture(bar, STAMP, { AnchorPoint = Vector2.new(0.5, 0.5), Position = REST, Size = UDim2.fromOffset(104, 104), Rotation = -10, ZIndex = 13 })
	local button = UI.bare({ Name = "Primary", Size = UDim2.fromScale(1, 1), ZIndex = 14, Parent = bar }, "", function() end)
	button:SetAttribute("PressSound", "")

	local function place()
		local wide, high = shell.Room()
		local narrow = shell.Panel.Size.X.Offset < L.NarrowW
		local left, gap = L.Photo + 20, L.Gap
		local footH = if legend then 0 elseif narrow then L.FootTall else L.FootH
		local head = if narrow then 9 else 0 -- em pé, a placa do nome passa por cima do canto
		file.Position, file.Size = UDim2.fromOffset(4, head), UDim2.fromOffset(L.Photo, 30)
		local from = if narrow and legend then (wide - L.Photo) / 2 else 4 -- a lenda em pé: a foto no meio, feito diploma
		photo.Position = UDim2.fromOffset(from, 38 + head)
		local row = 38 + head + L.PhotoH + 14
		for i, slot in slots do
			slot.Position = UDim2.fromOffset(from + (i - 1) * ((L.Photo - L.Slot) / (#slots - 1)), row)
		end
		local card = 20 + L.Icon + 38
		if narrow and legend then
			local top = row + L.Slot + 22
			gain.Position, gain.Size = UDim2.fromOffset(0, top), UDim2.fromOffset(wide, high - top)
		elseif narrow then
			gain.Position, gain.Size = UDim2.fromOffset(left, 32), UDim2.fromOffset(wide - left, row + L.Slot - 32)
			local y = row + L.Slot + 34
			lose.Position, lose.Size = UDim2.fromOffset(0, y), UDim2.fromOffset(wide, card)
			keep.Position, keep.Size = UDim2.fromOffset(0, y + card + 28), UDim2.fromOffset(wide, card)
			spreadLose(wide)
			spreadKeep(wide)
		else
			local w = wide - left
			lose.Position, lose.Size = UDim2.fromOffset(left, 20), UDim2.fromOffset(w, card)
			keep.Position, keep.Size = UDim2.fromOffset(left, 20 + card + 21), UDim2.fromOffset(w, card)
			spreadLose(w)
			spreadKeep(w)
			local top = if legend then 14 else 20 + 2 * (card + 21)
			gain.Position, gain.Size = UDim2.fromOffset(left, top), UDim2.fromOffset(w, high - footH - gap - top)
		end
		local gw, gh = gain.Size.X.Offset, gain.Size.Y.Offset
		if narrow or legend then -- a peça em cima, o texto embaixo
			local size = math.min(gw * 0.8, gh - 128)
			big.Position, big.Size = UDim2.new(0.5, 0, 0, size / 2 + 8), UDim2.fromOffset(size, size)
			title.Position, title.Size = UDim2.new(0, 12, 1, -120), UDim2.new(1, -24, 0, 40)
			more.Position, more.Size = UDim2.new(0, 12, 1, -80), UDim2.new(1, -24, 0, 40)
			sub.Position, sub.Size = UDim2.new(0, 10, 1, -40), UDim2.new(1, -20, 0, 32)
		else -- a peça de um lado, maior que o cartão
			local size = gh + 34
			big.Position, big.Size = UDim2.new(1, -size * 0.52, 0.5, -10), UDim2.fromOffset(size, size)
			local w, room = gw - size - 26, gh - 36
			title.Position, title.Size = UDim2.fromOffset(16, 27), UDim2.fromOffset(w, room * 0.33)
			more.Position, more.Size = UDim2.fromOffset(16, 27 + room * 0.33), UDim2.fromOffset(w, room * 0.4)
			sub.Position, sub.Size = UDim2.fromOffset(16, 27 + room * 0.73), UDim2.fromOffset(w, room * 0.27)
		end
		foot.Size = UDim2.new(1, 0, 0, footH)
		local noteW = if narrow then wide else 250
		note.Position, note.Size = UDim2.fromOffset(4, if narrow then 0 else 18), UDim2.fromOffset(noteW - 8, if narrow then 34 else footH - 32)
		bar.AnchorPoint = Vector2.new(1, 1)
		bar.Position, bar.Size = UDim2.fromScale(1, 1), UDim2.fromOffset(if narrow then wide else wide - noteW - 20, 70)
		local sum = 0
		for _, chip in chips do
			sum += chip.Wide
		end
		local x, room = if narrow then 0 else noteW, (if narrow then wide else wide - noteW) - (#chips - 1) * gap
		for _, chip in chips do
			local w = room * chip.Wide / sum
			chip.Frame.Position, chip.Frame.Size = UDim2.new(0, x, 1, -64), UDim2.fromOffset(w, 60)
			x += w + gap
		end
	end

	local ready = false
	local function show()
		if busy or legend then
			return
		end
		ready = Rules.Check(latest)
		note.Text = if ready then Locale.T("REBIRTH_FEE", { price = PanelKit.Money(Rules.Price(count) or 0) }) else Locale.T("REBIRTH_FIRST")
		bar.Visible = ready
		for i, step in Rules.Steps(latest) do
			local chip = chips[i]
			if chip then
				local money = step.Kind == "Wallet"
				chip.Frame.Visible = not ready
				chip.Text.Text = if money then PanelKit.Money(step.Have) .. "/" .. PanelKit.Money(step.Need) else step.Have .. "/" .. step.Need
				chip.Text.TextColor3 = if step.Ok then C.Gain else C.White
				chip.Tint(if step.Ok then GREEN else RED)
			end
		end
	end

	-- segurar: o servidor sabe quando começou; soltar antes do fim desiste
	local pressing: any = nil
	local function rest()
		pressing = nil
		fill(0)
		word.Text = Locale.T("REBIRTH_PRESS")
		tool.Position, tool.Rotation = REST, -10
	end
	local function start()
		if pressing or busy or not ready then
			return
		end
		local mine = {}
		pressing = mine
		word.Text = Locale.T("REBIRTH_PRESSING")
		UISound.Play("UiPress")
		task.spawn(function()
			local ok, why = ask("Start")
			if not ok and pressing == mine and alive() then
				rest()
				UI.shake(button)
				UISound.Play("UiDeny")
				PanelKit.Toast(why or "REBIRTH_NOT_NOW", "bad")
			end
		end)
		local from, calm = os.clock(), UI.lessMotion()
		while pressing == mine and alive() do
			local u = math.min(1, (os.clock() - from) / R.Hold)
			fill(u)
			if not calm then -- o carimbo sobe e treme de vontade
				tool.Position = REST + UDim2.fromOffset(math.sin(u * 90) * 3 * u, -34 * u)
				tool.Rotation = -10 + math.sin(u * 70) * 5 * u
			end
			if u >= 1 then
				break
			end
			task.wait()
		end
		if pressing ~= mine or not alive() then
			return
		end
		busy = true
		local ok, why, now = ask("Stamp")
		if not alive() then
			return
		elseif ok then
			pressing = nil
			foot.Visible = false
			party(shell, tonumber(now) or nextPiece, alive)
			return
		end
		busy = false
		rest()
		show()
		UI.shake(button)
		UISound.Play("UiDeny")
		PanelKit.Toast(why or "REBIRTH_NOT_NOW", "bad")
	end
	grip = function(down: boolean)
		if down then
			start()
		elseif pressing and not busy then
			rest()
			PanelKit.Toast("REBIRTH_HOLD", "info")
		end
	end

	rest()
	place()
	show()
	repaint = show
	shell.Fitted.Event:Connect(place)

	local touch: InputObject? = nil
	local function began(event: InputObject)
		local kind = event.UserInputType
		if not touch and (kind == Enum.UserInputType.MouseButton1 or kind == Enum.UserInputType.Touch) then
			touch = event
			RebirthPanel.Hold(true)
		end
	end
	button.InputBegan:Connect(began)
	local area = button:FindFirstChild("TouchArea")
	if area and area:IsA("GuiObject") then
		area.InputBegan:Connect(began)
	end
	table.insert(conns, UserInputService.InputEnded:Connect(function(event: InputObject)
		if touch and (event == touch or event.UserInputType == touch.UserInputType and event.UserInputType == Enum.UserInputType.MouseButton1) then
			touch = nil
			RebirthPanel.Hold(false)
		elseif event.KeyCode == Enum.KeyCode.ButtonA then
			RebirthPanel.Hold(false)
		end
	end))
	table.insert(conns, UserInputService.InputBegan:Connect(function(event: InputObject)
		if event.KeyCode == Enum.KeyCode.ButtonA and GuiService.SelectedObject == button then
			RebirthPanel.Hold(true)
		end
	end))
	ContextActionService:BindActionAtPriority(ACTION, function(_, state)
		RebirthPanel.Hold(state == Enum.UserInputState.Begin)
		return Enum.ContextActionResult.Sink
	end, false, Enum.ContextActionPriority.High.Value, Enum.KeyCode.Return, Enum.KeyCode.KeypadEnter)

	if not UI.lessMotion() then
		UI.popIn(photo)
		task.delay(0.35, function()
			if alive() then
				UI.popIn(big)
			end
		end)
	end
end

return RebirthPanel
