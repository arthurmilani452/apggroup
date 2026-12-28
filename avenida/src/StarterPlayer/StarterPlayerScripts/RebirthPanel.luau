--[[
	RebirthPanel (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A FICHA LIMPA (Config.Rebirth), o renascer: a pasta da pessoa na delegacia. De um lado a pasta de papelão, com a foto, as cinco peças de ouro
	e o carimbo esperando; do outro o que ela ganha, o que vai embora (riscado) e o que fica (conferido). Embaixo, ou o que ainda falta na base, ou o
	botão de carimbar: tem que segurar Config.Rebirth.Hold segundos, e soltar antes desiste. Quem confere tudo e troca o save é o servidor (Game/Rebirth).
	  RebirthPanel.Button(shell, atual)       o carimbo redondo na faixa do painel da BASE; `atual()` devolve o State de agora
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
local Bits = require(script.Parent:WaitForChild("PanelBits"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local ShelfPanel = require(script.Parent:WaitForChild("ShelfPanel"))
local Skin = require(script.Parent:WaitForChild("Skin"))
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
local INK, PAPER, RED, GOLD = rgb("#2B2233"), rgb("#FFF1CF"), rgb("#E8323C"), rgb("#FFC53D")
local KRAFT, FLAP, LINE = rgb("#E8A04E"), rgb("#A8622A"), rgb("#D9C49A") -- a pasta de papelão, a orelha dela e as linhas do formulário
local WALL, WALL_LINE = rgb("#BFD0EA"), rgb("#7F95BB") -- a parede de medir altura
local MIDDLE, CENTER = Vector2.new(0.5, 0.5), Enum.TextXAlignment.Center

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

-- escrito à mão, de caneta
local function hand(parent: Instance, name: string, text: string, color: Color3, max: number, props: { [string]: any }): TextLabel
	props.Name, props.Text, props.TextColor3, props.Parent = name, text, color, parent
	props.Font, props.TextScaled, props.BackgroundTransparency = Enum.Font.PermanentMarker, true, 1
	return UI.create("TextLabel", props, { UI.create("UITextSizeConstraint", { MaxTextSize = math.ceil(max * math.max(1, UI.currentScale())) }) }) -- (o limite é na tela, não no desenho)
end

-- o xis de quem vai embora: a bolinha escura na quina, com os dois riscos nascendo um depois do outro. Do tamanho do certo de quem fica
local function cross(parent: Instance, center: UDim2, side: number, z: number, wait: number)
	local ball = UI.create("Frame", { Name = "Cross", AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(side, side), BackgroundColor3 = C.Ink, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = parent }, { UI.corner(99) })
	for i, turn in { 45, -45 } do
		local long, thick = side * 0.66, side * 0.19
		local line = UI.create("Frame", {
			Name = "Pen", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(long, thick), Rotation = turn, BackgroundColor3 = rgb("#FF6B6B"), BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = ball,
		}, { UI.corner(99) })
		if not UI.lessMotion() then
			line.Size = UDim2.fromOffset(0, thick)
			task.delay(wait + i * 0.08, function()
				if line.Parent then
					TweenService:Create(line, TweenInfo.new(0.13, Enum.EasingStyle.Quad), { Size = UDim2.fromOffset(long, thick) }):Play()
				end
			end)
		end
	end
end

-- o cartão com uma turma de coisas, em duas filas: riscadas (vai embora) ou conferidas (fica)
local function group(parent: Instance, name: string, title: string, tone: string, list: { { string } }, lose: boolean): (Frame, (number, number) -> ())
	local card = Toy.Card(parent, { Name = name, ZIndex = 4 }, tone)
	UI.label({ Name = "Title", Position = UDim2.fromOffset(12, 10), Size = UDim2.new(1, -24, 0, L.Head), Text = title, Font = UI.TitleFont, StrokeThickness = 4, ZIndex = 3, Parent = card })
	local cells = {}
	for i, one in list do
		local cell = UI.create("Frame", { Name = one[1], BackgroundTransparency = 1, ZIndex = 3, Parent = card })
		local at, size = UDim2.new(0.5, 0, 0, L.Icon / 2), L.Icon
		local icon: ImageLabel
		if one[1] == "Shelf" then -- a melhor relíquia que ela tem
			local best = TrophyRules.Top(latest.Trophies, 1)[1]
			icon = ShelfPanel.Picture(cell, if best then best.Trophy else TrophyRules.List[1], { AnchorPoint = MIDDLE, Position = at, Size = UDim2.fromOffset(size, size), ZIndex = 3 })
		else
			icon = PanelKit.Sticker(cell, "Icon", one[2], at, size, 3, (i * 37) % 9 - 4)
		end
		UI.label({ Name = "Name", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.new(1, 0, 0, Bits.Small), Text = Locale.T("REBIRTH_ITEM_" .. one[1]), Font = UI.TitleFont, StrokeThickness = 3, ZIndex = 5, Parent = cell })
		local corner = at + UDim2.fromOffset(size * 0.46, -size * 0.2)
		if lose then
			icon.ImageTransparency = 0.25
			cross(cell, corner, 32, 4, 0.3 + i * L.Step)
		else
			Bits.Check(cell, corner, 28, 4)
		end
		cells[i] = cell
	end
	return card, function(wide: number, high: number)
		local cols, top = L.Cols, L.Head + 18
		local w, h = (wide - 12) / cols, (high - top - 14) / math.ceil(#cells / cols)
		for i, cell in cells do
			local line = (i - 1) // cols
			local here = math.min(cols, #cells - line * cols) -- a última fila, incompleta, fica no meio
			cell.Position, cell.Size = UDim2.fromOffset(wide / 2 + ((i - 1) % cols - here / 2) * w, top + line * h), UDim2.fromOffset(w, h - 6)
		end
	end
end

-- a foto da delegacia: a parede de medir altura, o rosto dela, a moldura e o pino. O ladrãozinho fica só enquanto a foto não chega
local function mugshot(parent: Instance, count: number): Frame
	local player = Players.LocalPlayer
	local photo = UI.create("Frame", { Name = "Photo", AnchorPoint = MIDDLE, Rotation = -2.5, BackgroundTransparency = 1, ZIndex = 5, Parent = parent })
	local window = UI.create("Frame", { Name = "Wall", Position = UDim2.fromScale(0.09, 0.07), Size = UDim2.fromScale(0.82, 0.55), BackgroundColor3 = WALL, BorderSizePixel = 0, ClipsDescendants = true, Skin = false, ZIndex = 5, Parent = photo })
	for i = 1, 6 do
		UI.create("Frame", { Name = "Mark", Position = UDim2.fromScale(0, i / 6 - 0.06), Size = UDim2.new(1, 0, 0, if i % 2 == 0 then 4 else 2), BackgroundColor3 = WALL_LINE, BorderSizePixel = 0, Skin = false, ZIndex = 5, Parent = window })
	end
	local mask = Toy.Image(window, "Mask", "cara_3", { AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1.06), Size = UDim2.fromScale(1, 1), ScaleType = Enum.ScaleType.Fit, ZIndex = 6 })
	local face = UI.create("ImageLabel", {
		Name = "Face", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 2), Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit, ZIndex = 7, Parent = window,
		Image = if player and player.UserId > 0 then "rbxthumb://type=AvatarBust&id=" .. player.UserId .. "&w=150&h=150" else "",
	})
	task.spawn(function()
		while face.Parent and not face.IsLoaded do
			task.wait(0.25)
		end
		mask.Visible = false
	end)
	Toy.Image(photo, "Frame", "toy_foto", { Size = UDim2.fromScale(1, 1), ZIndex = 8, ImageColor3 = if count >= R.Max then rgb("#FFE08A") else C.White })
	if not AssetIds.toy_foto then
		UI.create("Frame", { Name = "Plain", Size = UDim2.fromScale(1, 1), BackgroundColor3 = C.White, Skin = false, ZIndex = 4, Parent = photo }, { UI.corner(10), UI.border(INK, 3) })
	end
	hand(photo, "Who", if player then player.DisplayName else "", INK, 36, { Position = UDim2.fromScale(0.1, 0.65), Size = UDim2.fromScale(0.8, 0.14), ZIndex = 9 })
	hand(photo, "Crime", Locale.T("REBIRTH_CRIME_" .. count + 1), RED, 28, { Position = UDim2.fromScale(0.07, 0.785), Size = UDim2.fromScale(0.86, 0.11), Rotation = -1, ZIndex = 9 })
	Toy.Image(photo, "Pin", "toy_pino", { AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.62, 0.02), Size = UDim2.fromOffset(38, 38), ImageColor3 = rgb("#FF5A5F"), ZIndex = 10 })
	return photo
end

-- a marca de tinta do carimbo, no papel
local function inked(parent: Instance, name: string, center: UDim2, wide: number, turn: number, z: number): Frame
	local high = wide * 0.25
	local mark = UI.create("Frame", { Name = name, AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(wide, high), Rotation = turn, BackgroundTransparency = 1, ZIndex = z, Parent = parent }, { UI.corner(high * 0.18), UI.border(RED, high * 0.07) })
	UI.create("TextLabel", { Name = "Text", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.9, 0.7), BackgroundTransparency = 1, Font = UI.TitleFont, Text = Locale.T("REBIRTH_TITLE"), TextColor3 = RED, TextScaled = true, ZIndex = z, Parent = mark })
	return mark
end

-- a pasta da delegacia: a capa de papelão com a orelha, as folhas do formulário, a foto e a fila das cinco peças de ouro. No canto da folha, o
-- carimbo esperando; na de quem já é lenda, a marca dele
local function folder(parent: Instance, count: number): (Frame, Frame, ImageLabel, (number, number, boolean) -> ())
	local legend = count >= R.Max
	local card = Toy.Card(parent, { Name = "File", Radius = 18, ZIndex = 4 }, KRAFT)
	local papers: { Frame } = {}
	for i, turn in { 2.4, -1.2 } do
		papers[i] = UI.create("Frame", { Name = "Paper" .. i, AnchorPoint = MIDDLE, Rotation = turn, BackgroundColor3 = if i == 1 then PAPER:Lerp(KRAFT, 0.3) else PAPER, BorderSizePixel = 0, Skin = false, ZIndex = 1 + i, Parent = card }, { UI.corner(8), UI.border(INK, 2.5) })
	end
	for i = 1, L.Lines do
		UI.create("Frame", { Name = "Rule", Position = UDim2.fromScale(0.05, i / (L.Lines + 1)), Size = UDim2.new(0.9, 0, 0, 3), BackgroundColor3 = LINE, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = papers[2] })
	end
	local flap = Bits.Tag(card, "Flap", Locale.T("REBIRTH_FILE"), FLAP, UDim2.new(), L.Flap, 4, -2)
	local photo = mugshot(card, count)
	local stamp = RebirthPanel.Picture(card, STAMP, { AnchorPoint = MIDDLE, Size = UDim2.fromOffset(L.Stamp, L.Stamp), Rotation = 8, ZIndex = 6 })
	local mark = if legend then inked(card, "Clean", UDim2.new(), L.Mark, -9, 7) else nil
	local slots: { Frame } = {}
	for i = 1, R.Max do
		local mine, now = i <= count, i == count + 1
		local slot = Toy.Card(card, { Name = "Slot" .. i, Size = UDim2.fromOffset(L.Slot, L.Slot), Radius = 14, ZIndex = 5 }, if mine then "Lendario" else "Noite")
		local picture = RebirthPanel.Picture(slot, i, { AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.48), Size = UDim2.fromScale(0.98, 0.98), ZIndex = 3 })
		picture.ImageTransparency = if mine or now then 0 else 0.62
		if now then -- a caneta marcou a próxima
			Toy.Image(slot, "Ring", "toy_rabisco", { AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(L.Slot * 1.6, L.Slot * 1.44), Rotation = -8, ZIndex = 4 })
		end
		slots[i] = slot
	end
	return card, photo, stamp, function(wide: number, high: number, flat: boolean)
		local size = if flat then L.Photo else L.PhotoTall
		photo.Size = UDim2.fromOffset(size[1], size[2])
		photo.Position = if flat then UDim2.fromOffset(wide / 2, L.Flap + 24 + size[2] / 2) else UDim2.fromOffset(20 + size[1] / 2, high / 2)
		-- deitada, a folha atrás da foto e as peças embaixo; em pé, a folha e as peças do lado dela
		local x, y = if flat then 20 else size[1] + 6, if flat then 40 else 50
		local w, h = wide - x - 18, high - y - L.Slot - 34
		for _, paper in papers do
			paper.Position, paper.Size = UDim2.fromOffset(x + w / 2, y + h / 2), UDim2.fromOffset(w, h)
		end
		flap.Position = UDim2.fromOffset(if flat then 14 + flap.Size.X.Offset / 2 else size[1] + 34 + flap.Size.X.Offset / 2, L.Flap / 2 + 8)
		stamp.Position = if flat then UDim2.fromOffset(wide - L.Stamp * 0.56, y + h - L.Stamp * 0.42) else UDim2.fromOffset(wide - L.Stamp * 0.62, y + h * 0.52)
		if mark then
			mark.Position = if flat then UDim2.fromOffset(wide / 2, y + h - 44) else UDim2.fromOffset(x + w * 0.56, y + h * 0.56)
		end
		local from = if flat then 16 else size[1] + 40
		for i, slot in slots do
			slot.Position = UDim2.fromOffset(from + (i - 1) * (wide - 16 - L.Slot - from) / (#slots - 1), high - L.Slot - 18)
		end
	end
end

-- o que enche por dentro de um cartão, da esquerda para a direita
local function filler(card: Frame, from: string, to: string): (number) -> ()
	local room = UI.create("Frame", { Name = "Room", Position = UDim2.fromOffset(4, 4), Size = UDim2.new(1, -8, 1, -14), BackgroundTransparency = 1, ZIndex = 2, Parent = card })
	local fill = UI.create("Frame", { Name = "Fill", BackgroundColor3 = C.White, BorderSizePixel = 0, Skin = false, Visible = false, ZIndex = 2, Parent = room }, {
		UI.corner(12), UI.create("UIGradient", { Color = ColorSequence.new(rgb(from), rgb(to)), Rotation = 90 }),
	})
	return function(value: number)
		fill.Visible, fill.Size = value > 0, UDim2.new(value, (1 - value) * 24, 1, 0) -- pouco cheio, ainda cabe a ponta redonda
	end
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
	Bits.Tag(button, "Paper", Locale.T("REBIRTH_TITLE"), "Perigo", UDim2.new(0.5, 0, 1, -4), 34, 11, -4)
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
	-- a janela escurece, a folha vem para a frente e o carimbo cai nela
	UI.create("Frame", { Name = "Dim", Position = UDim2.fromOffset(-14, -10), Size = UDim2.new(1, 28, 1, 24), BackgroundColor3 = C.Ink, BackgroundTransparency = 0.35, BorderSizePixel = 0, Skin = false, ZIndex = 18, Parent = body }, { UI.corner(20) })
	local slip = Toy.Card(body, { Name = "Slip", AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.52), Size = UDim2.fromOffset(L.Slip[1], L.Slip[2]), Rotation = -5, ZIndex = 19 }, PAPER)
	for i = 1, 5 do
		UI.create("Frame", { Name = "Rule", Position = UDim2.fromScale(0.06, i / 6), Size = UDim2.new(0.88, 0, 0, 3), BackgroundColor3 = LINE, BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = slip })
	end
	local mark = inked(body, "Ink", UDim2.fromScale(0.5, 0.52), L.Slip[1] * 0.84, -8, 20)
	mark.Visible = false
	UI.popIn(slip)
	local function thump()
		mark.Visible = true
		UISound.Play("Hit_Guard")
	end
	if calm then
		thump()
		task.wait(0.7)
	else
		task.wait(0.22)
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
	-- o prêmio, na janela inteira
	local prize = Toy.Card(body, { Name = "Prize", Position = UDim2.fromOffset(-4, -4), Size = UDim2.new(1, 8, 1, 8), Radius = 20, ZIndex = 30 }, "Lendario")
	Toy.Rays(prize, 0.3)
	local _, high = shell.Room()
	local size = math.min(330, high * 0.55) * L.Grow[count]
	local picture = RebirthPanel.Picture(prize, count, { AnchorPoint = MIDDLE, Position = UDim2.fromScale(0.5, 0.32), Size = UDim2.fromOffset(size, size), ZIndex = 3 })
	Toy.Title(prize, Locale.T(if count >= R.Max then "REBIRTH_LEGEND" else "REBIRTH_PIECE_" .. count), { Name = "Piece", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0.61), Size = UDim2.new(1, -30, 0, 62), ZIndex = 3 })
	UI.label({ Name = "Times", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0.61, 64), Size = UDim2.new(1, -30, 0, 58), Text = Locale.T("REBIRTH_TIMES", { n = times(count) }), Font = UI.TitleFont, TextColor3 = C.Gain, StrokeThickness = 5, ZIndex = 3, Parent = prize })
	UI.label({ Name = "Again", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0.61, 128), Size = UDim2.new(1, -30, 0, 32), Text = Locale.T("REBIRTH_AGAIN"), Font = UI.NumberFont, StrokeThickness = 4, ZIndex = 3, Parent = prize })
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

	local icon = shell.Panel:FindFirstChild("Icon") :: ImageLabel? -- no cabeçalho, o carimbo
	if icon and AssetIds.toy_ouros then
		icon.Image, icon.ImageRectSize = AssetIds.toy_ouros, Vector2.new(L.Cell, L.Cell)
		icon.ImageRectOffset = Vector2.new((STAMP - 1) % 3 * L.Cell, (STAMP - 1) // 3 * L.Cell)
	end
	local clues = UI.create("Frame", { Name = "Clues", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 4, Parent = shell.Band }) -- as coisas da delegacia, do lado do X
	for i, thing in { "mood_algema", "peca_distintivo", "sirene" } do
		PanelKit.Sticker(clues, "Clue" .. i, thing, UDim2.new(1, -388 + i * 88, 0.5, -2), 68, 4, (i - 2) * 9)
	end
	local file, photo, still, spreadFile = folder(body, count)

	-- o que ganha: a peça grande, passando da beirada
	local gain = Toy.Card(body, { Name = "Gain", ZIndex = 5 }, "Lendario")
	Toy.Rays(gain, 0.3)
	local tag = if legend then nil else Bits.Tag(gain, "Tag", Locale.T("REBIRTH_GAIN"), "Epico", UDim2.new(), L.Flap, 4, -2)
	local big = RebirthPanel.Picture(gain, nextPiece, { AnchorPoint = MIDDLE, ZIndex = 4 })
	local title = Toy.Title(gain, Locale.T(if legend then "REBIRTH_LEGEND" else "REBIRTH_PIECE_" .. nextPiece), { Name = "Piece", ZIndex = 5 })
	local more = UI.label({ Name = "Times", Text = Locale.T("REBIRTH_TIMES", { n = times(nextPiece) }), Font = UI.TitleFont, TextColor3 = C.Gain, StrokeThickness = 5, ZIndex = 5, Parent = gain })
	local sub = UI.label({ Name = "Forever", Text = Locale.T(if legend then "REBIRTH_LEGEND_SUB" else "REBIRTH_FOREVER"), Font = UI.NumberFont, StrokeThickness = 3.5, TextWrapped = legend, ZIndex = 5, Parent = gain })

	local lose, spreadLose = group(body, "Lose", Locale.T("REBIRTH_LOSE"), "Perigo", LOSE, true)
	local keep, spreadKeep = group(body, "Keep", Locale.T("REBIRTH_KEEP"), "Dinheiro", KEEP, false)
	lose.Visible, keep.Visible = not legend, not legend

	-- embaixo: o que falta na base, cada coisa com a barra dela, ou o botão de carimbar com a taxa
	local foot = UI.create("Frame", { Name = "Foot", AnchorPoint = Vector2.new(1, 1), Position = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Visible = not legend, ZIndex = 5, Parent = body })
	local note = UI.label({ Name = "Note", Text = "", Font = UI.NumberFont, StrokeThickness = 3.5, ZIndex = 16, Parent = foot })
	local chips: { { Frame: Frame, Text: TextLabel, Fill: (number) -> (), Check: Frame } } = {}
	for i, step in Rules.Steps(snapshot) do
		local chip = Toy.Card(foot, { Name = step.Kind, Size = UDim2.fromOffset(140, L.Chip), Radius = 14, ZIndex = 6 }, "Noite")
		local fillChip = filler(chip, "#6CC4FF", "#2F86F2")
		PanelKit.Sticker(chip, "Icon", STEP_ICON[step.Kind], UDim2.new(0, 28, 0.5, -5), L.Chip + 12, 4)
		local text = UI.label({ Name = "Text", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 57, 0.5, -1), Size = UDim2.new(1, -75, 0, 30), Text = "", Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 4, Parent = chip })
		chips[i] = { Frame = chip, Text = text, Fill = fillChip, Check = Bits.Check(chip, UDim2.new(1, -7, 0, 3), 27, 5) } -- (menor que o número: não encosta no fim dele)
	end
	local bar = Toy.Card(foot, { Name = "Bar", Size = UDim2.fromOffset(400, 90), Radius = 18, ZIndex = 6 }, "Dinheiro")
	local fill = filler(bar, "#FFE36B", "#FFAE1F")
	local word = UI.label({ Name = "Word", Text = Locale.T("REBIRTH_PRESS"), Font = UI.TitleFont, StrokeThickness = 4.5, ZIndex = 5, Parent = bar })
	local REST = UDim2.new(0, L.Tool * 0.5, 0.5, -20)
	local tool = RebirthPanel.Picture(bar, STAMP, { AnchorPoint = MIDDLE, Position = REST, Size = UDim2.fromOffset(L.Tool, L.Tool), Rotation = -10, ZIndex = 6 })
	local button = UI.bare({ Name = "Primary", Size = UDim2.fromScale(1, 1), ZIndex = 14, Parent = bar }, "", function() end)
	button:SetAttribute("PressSound", "")

	local ready = false
	local function place()
		local wide, high = shell.Room()
		local flat, gap = shell.Panel.Size.X.Offset >= L.NarrowW, L.Gap
		clues.Visible = flat -- na janela estreita o lugar é do título
		local left = if flat then L.File + gap else 0 -- onde começa a coluna do que ganha
		local fw, fh = if flat then L.File else wide, if flat then high else L.FileTall
		file.Size = UDim2.fromOffset(fw, fh)
		spreadFile(fw, fh, flat)
		local top, footH = if flat then 0 else fh + gap, if flat then L.Foot else L.FootTall
		local gw = wide - left
		local gh = if legend then high - top else high - top - L.List - footH - 2 * gap
		gain.Position, gain.Size = UDim2.fromOffset(left, top), UDim2.fromOffset(gw, gh)
		if legend then -- a peça em cima, o texto embaixo
			local size = math.min(gw * 0.8, gh - 196)
			big.Position, big.Size = UDim2.new(0.5, 0, 0, size / 2 + 10), UDim2.fromOffset(size, size)
			title.Position, title.Size = UDim2.new(0, 16, 1, -194), UDim2.new(1, -32, 0, 66)
			more.Position, more.Size = UDim2.new(0, 16, 1, -128), UDim2.new(1, -32, 0, 56)
			sub.Position, sub.Size = UDim2.new(0, 16, 1, -72), UDim2.new(1, -32, 0, 58)
		else
			local size = math.min((gh + 26) * L.Grow[nextPiece], gw - 360) -- em pé, a letra fica com o lugar dela
			big.Position, big.Size = UDim2.new(1, -size * 0.5, 0.5, -5), UDim2.fromOffset(size, size)
			local w, lines = gw - size - 14, (gh - L.Flap - 34) / 10
			local y = L.Flap + 16;
			(tag :: Frame).Position = UDim2.fromOffset(12 + (tag :: Frame).Size.X.Offset / 2, L.Flap / 2 + 8)
			title.Position, title.Size = UDim2.fromOffset(16, y), UDim2.fromOffset(w, lines * 3.4)
			more.Position, more.Size = UDim2.fromOffset(16, y + lines * 3.5), UDim2.fromOffset(w, lines * 4.2)
			sub.Position, sub.Size = UDim2.fromOffset(16, y + lines * 7.9), UDim2.fromOffset(w, lines * 2.1)
		end
		local half, y = (gw - gap) / 2, top + gh + gap
		lose.Position, lose.Size = UDim2.fromOffset(left, y), UDim2.fromOffset(half, L.List)
		keep.Position, keep.Size = UDim2.fromOffset(left + half + gap, y), UDim2.fromOffset(half, L.List)
		spreadLose(half, L.List)
		spreadKeep(half, L.List)

		foot.Size = UDim2.fromOffset(gw, footH)
		bar.Size = UDim2.fromOffset(gw, footH)
		local from = L.Tool -- a palavra e a taxa ficam no que sobra do carimbo
		word.Position, word.Size = UDim2.fromOffset(from, footH / 2 - 40), UDim2.fromOffset(gw - from - 24, 46)
		if ready then
			note.TextXAlignment, note.TextColor3 = CENTER, C.Action
			note.Position, note.Size = UDim2.fromOffset(from, footH / 2 + 8), UDim2.fromOffset(gw - from - 24, 28)
		else
			note.TextXAlignment, note.TextColor3 = Enum.TextXAlignment.Left, C.White
			note.Position, note.Size = UDim2.fromOffset(4, 0), UDim2.fromOffset(gw - 8, 28)
		end
		-- o que falta: numa fila só; em pé, o dinheiro vai para a de baixo
		local row = if flat then #chips else #chips - 1
		local unit = (gw - (row - 1) * gap) / (if flat then row + 0.7 else row)
		local x = 0
		for i, chip in chips do
			local alone = i > row
			local w = if alone then gw elseif i == #chips then unit * 1.7 else unit
			chip.Frame.Position, chip.Frame.Size = UDim2.fromOffset(if alone then 0 else x, 41 + (if alone then L.Chip + gap else 0)), UDim2.fromOffset(w, L.Chip)
			x += w + gap
		end
	end

	local function show()
		if busy or legend then
			return
		end
		ready = Rules.Check(latest)
		still.Visible = not ready -- na hora de carimbar ele está no botão
		note.Text = if ready then Locale.T("REBIRTH_FEE", { price = PanelKit.Money(Rules.Price(count) or 0) }) else Locale.T("REBIRTH_FIRST")
		bar.Visible = ready
		for i, step in Rules.Steps(latest) do
			local chip = chips[i]
			if chip then
				chip.Frame.Visible = not ready
				chip.Text.Text = if step.Kind == "Wallet" then PanelKit.Money(step.Have) .. "/" .. PanelKit.Money(step.Need) else step.Have .. "/" .. step.Need
				Skin.Tone(chip.Frame, if step.Ok then "Dinheiro" else "Noite")
				chip.Fill(if step.Ok then 0 else step.Have / step.Need)
				chip.Check.Visible = step.Ok
			end
		end
		place()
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

	still.Visible = not legend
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

	UI.queue({ file, gain, lose, keep }, 0.05)
	if not UI.lessMotion() then
		UI.popIn(photo, 0.2)
		UI.popIn(big, 0.3)
	end
end

return RebirthPanel
