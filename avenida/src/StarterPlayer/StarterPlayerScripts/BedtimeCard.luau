--[[
	BedtimeCard (ModuleScript em StarterPlayer > StarterPlayerScripts): os desenhos do BOA NOITE, LADRÃO (medidas no Shared/BedtimeBook). O cartão é o céu da noite dos do
	amanhã (as peças são as do TomorrowCard.Kit): em cima, HOJE num fim de tarde laranja; embaixo, AMANHÃ com cada coisa na janelinha acesa. Só desenha: quando ele abre e
	fecha é do Bedtime, e os números são os do servidor (Game/Bedtime.Open).
	  BedtimeCard.Open(info, Close, sem cena?) -> { Gui, Drop() }   o cartão: do lado direito com a tela deitada; no pé, com ela em pé. Close = tocou no botão (ou o B do
	                                                                controle, ou o Esc). sem cena = o fundo escurece, porque não tem o quarto atrás
	  BedtimeCard.Ask(opt, Go) -> cartão                            o convite do canto (opt e cartão: os do TomorrowCard); Go = tocou em VER
	  BedtimeCard.Moon(parent, centro, tamanho, z, giro?)           a lua de máscara e touca; sem a imagem dela, a lua do amanhã
]]

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Book = require(Shared:WaitForChild("BedtimeBook"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local BasePanel = require(script.Parent:WaitForChild("BasePanel"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local PrizeWords = require(script.Parent:WaitForChild("PrizeWords"))
local TomorrowCard = require(script.Parent:WaitForChild("TomorrowCard"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local BedtimeCard = {}
BedtimeCard.Name = "AvenidaBoaNoite" -- a cena deixa esta tela de pé (as outras "Avenida..." ela esconde)

local C, K, M = UI.Colors, TomorrowCard.Kit, Book.Card
local MIDDLE, CENTER, LEFT = Vector2.new(0.5, 0.5), Enum.TextXAlignment.Center, Enum.TextXAlignment.Left
local DUSK, SUN, DAY, NIGHT = Color3.fromHex("#F2853B"), Color3.fromHex("#FFD36B"), Color3.fromHex("#E8472F"), Color3.fromHex("#4B63E0")
local GOLD, BROWN = Color3.fromHex("#FFD75E"), Color3.fromHex("#7A2A12")

function BedtimeCard.Moon(parent: Instance, center: UDim2, size: number, z: number, tilt: number?)
	if (AssetIds.toy_boanoite or "") ~= "" then
		PanelKit.Sticker(parent, "Moon", "toy_boanoite", center, size, z, tilt)
	else
		MalaModel.Picture(parent, "LuaAmanha", { AnchorPoint = MIDDLE, Position = center, Size = UDim2.fromOffset(size, size), Rotation = tilt or 0, ZIndex = z }).Name = "Moon"
	end
end

---------------------------------------------------------------------
-- HOJE
---------------------------------------------------------------------

-- uma das três colunas: o desenho pulando para fora por cima, o número e o que ele é
local function column(plate: Frame, name: string, x: number, w: number, value: string, say: string): TextLabel
	local label = UI.label({
		Name = name, AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0, x, 1, -35), Size = UDim2.fromOffset(w - 10, 38), Text = value, Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 3.5,
		ZIndex = 6, Parent = plate,
	})
	UI.label({
		Name = name .. "Say", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0, x, 1, -13), Size = UDim2.fromOffset(w - 14, 23), Text = say, Font = UI.NumberFont, TextColor3 = BROWN, StrokeThickness = 0,
		ZIndex = 6, Parent = plate,
	})
	return label
end

local function today(face: Frame, info: any, y: number)
	local plate = Toy.Card(face, { Name = "Today", Position = UDim2.fromOffset(14, y), Size = UDim2.new(1, -28, 0, M.Today), Radius = 18, ZIndex = 4 }, DUSK)
	-- o sol se pondo atrás do prédio, com os raios
	local sky = UI.create("Frame", { Name = "Sky", Position = UDim2.fromOffset(4, 4), Size = UDim2.new(1, -8, 1, -14), BackgroundTransparency = 1, ClipsDescendants = true, ZIndex = 2, Parent = plate })
	for i, size in { 178, 128, 84 } do
		K.Plain(sky, "Sun", UDim2.new(0.5, -size / 2, 1, -34 - size / 2), UDim2.fromOffset(size, size), SUN, ({ 0.78, 0.6, 0.25 })[i], 99, 2)
	end
	K.Plain(sky, "Ground", UDim2.new(0, 0, 1, -66), UDim2.new(1, 0, 0, 80), SUN, 0.12, 0, 3)
	local w = (M.W - 28) / 3
	local art = UDim2.new(0, w * 0.5, 0, 34)
	PanelKit.Sticker(plate, "Bag", "malote", art, M.Art, 5, -6)
	local runs = column(plate, "Runs", w * 0.5, w, tostring(info.Runs), Locale.T(if info.Runs == 1 then "BED_RUN" else "BED_RUNS"))
	PanelKit.Sticker(plate, "Cash", if (AssetIds.mi_dinheiro or "") ~= "" then "mi_dinheiro" else "dinheiro", art + UDim2.fromOffset(w * 2, 0), M.Art, 5, 6)
	local money = column(plate, "Money", w * 2.5, w, PrizeWords.Money(info.Money), Locale.T("BED_MONEY"))
	local paint = BasePanel.Picture(plate, "Building", { AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0, 82), Size = UDim2.fromOffset(M.Art * 1.42, M.Art * 1.42), ZIndex = 5 })
	paint(info.To)
	local grew = info.To - info.From
	column(plate, "Level", w * 1.5, w, Locale.T("BED_LEVEL", { n = info.To }), Locale.T(if grew > 0 then "BED_LEVEL_UP" else "BED_LEVEL_SAY", { n = grew }))
	if info.Runs > 0 then
		UI.countTo(runs, 0, info.Runs, M.Count, function(n)
			runs.Text = tostring(math.floor(n + 0.5))
		end)
	end
	if info.Money > 0 then
		UI.countTo(money, 0, info.Money, M.Count, function(n)
			money.Text = PrizeWords.Money(math.floor(n + 0.5))
		end)
	end
	Toy.Sign(face, Locale.T("BED_TODAY"), DAY, UDim2.fromOffset(60, y - 2), M.Sign, 180, 8).Rotation = -5
end

---------------------------------------------------------------------
-- AMANHÃ
---------------------------------------------------------------------

-- { título, o resto, a figura na janelinha }: a mala e o presente falam como no bilhete do amanhã
local function tell(line: any, hours: number): (string, string, (Frame) -> ())
	if line.Id == "Mala" then
		return K.Tell({ Id = "Mala", Mala = { Kind = line.Kind }, At = line.At } :: any)
	elseif line.Id == "Gift" then
		return K.Tell(line)
	end
	local title, more, image, grow = Locale.T("BED_CODE"), "", "celular", 0.82
	if line.Id == "Night" then
		title, more, image = Locale.T("BED_NIGHT", { money = PrizeWords.Money(line.Money) }), Locale.T("BED_NIGHT_SAY", { h = hours }), "cofre"
	elseif line.Id == "Double" then
		title, image, grow = Locale.T("BED_DOUBLE"), "malote", 0.92
	end
	return title, if more == "" then K.When(line.At) else more, function(frame)
		K.Sticker(frame, image, grow)
	end
end

local function tomorrow(face: Frame, info: any, y: number): { GuiObject }
	Toy.Sign(face, Locale.T("TOMORROW_TITLE"), NIGHT, UDim2.fromOffset(84, y + M.Sign / 2 - 4), M.Sign, 220, 8).Rotation = -3
	local rows = {}
	for i, line in info.Lines do
		local row = UI.create("Frame", {
			Name = "Row" .. line.Id, AnchorPoint = MIDDLE, Position = UDim2.new(0.5, 0, 0, y + M.Sign + 4 + (i - 0.5) * M.Row), Size = UDim2.fromOffset(M.W - 2 * M.Pad, M.Row), BackgroundTransparency = 1, ZIndex = 5,
			Parent = face,
		})
		local title, more, draw = tell(line, info.Hours)
		local x, middle = M.Eye + 14, M.Row / 2
		K.Slot(row, "Slot", M.Eye / 2, middle, M.W - 2 * M.Pad - M.Eye / 2, M.Slot, true)
		draw(K.Window(row, "Eye", M.Eye / 2, middle, M.Eye))
		K.Text(row, "Title", title, x, middle - 27, M.W - 2 * M.Pad - x - 12, 30)
		K.Text(row, "More", more, x, middle + 2, M.W - 2 * M.Pad - x - 12, 24, { Font = UI.NumberFont, TextColor3 = GOLD, StrokeThickness = 0 })
		table.insert(rows, row)
	end
	return rows
end

---------------------------------------------------------------------
-- O cartão
---------------------------------------------------------------------

function BedtimeCard.Open(info: any, close: () -> (), alone: boolean?): { Gui: ScreenGui, Drop: () -> () }
	local gui = UI.create("ScreenGui", {
		Name = BedtimeCard.Name, ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = Config.Cutscenes.DisplayOrder + 2, ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		Parent = Players.LocalPlayer:WaitForChild("PlayerGui"),
	})
	if alone then
		K.Plain(gui, "Shade", UDim2.fromScale(0, 0), UDim2.fromScale(1, 1), Color3.fromHex("#0B1036"), 0.3, 0, 1)
	end
	local list = M.Head + 12 + M.Today + 14 -- onde o AMANHÃ começa
	local go = list + M.Sign + 4 + #info.Lines * M.Row + 12
	local h = go + M.Go.H + 8 + M.Bye + 14
	local face = UI.create("Frame", { Name = "Card", Size = UDim2.fromOffset(M.W, h), BackgroundTransparency = 1, Active = true, ZIndex = 2, Parent = gui })
	local function fit(): UDim2
		local area, k = UI.area(gui), UI.currentScale()
		local wide = area.X > area.Y
		local small = math.min(1, (area.Y - 2 * 10) / ((h + M.Out) * k), (area.X - 2 * 10) / (M.W * k))
		UI.autoScale(face, small)
		face.AnchorPoint = if wide then Vector2.new(1, 0.5) else Vector2.new(0.5, 1)
		return if wide then UDim2.new(1, -M.Side * k * small, 0.5, M.Out * k * small / 2) else UDim2.new(0.5, 0, 1, -math.max(10, M.Low * k * small))
	end
	face.Position = fit()

	K.Paper(face, 0, M.Head - 4)
	BedtimeCard.Moon(face, UDim2.fromOffset(M.Moon * 0.45, 17), M.Moon, 9, -6)
	Toy.Title(face, UI.upper(Locale.T("BED_TITLE")), {
		Name = "Title", Position = UDim2.fromOffset(M.Moon * 0.98, 13), Size = UDim2.fromOffset(M.W - M.Moon * 0.98 - 20, 46), TextXAlignment = LEFT, StrokeThickness = 5, ZIndex = 7,
	})
	today(face, info, M.Head + 12)
	local rows = tomorrow(face, info, list)
	local left = false
	local function press()
		if not left then
			left = true
			UISound.Play("UiClose")
			close()
		end
	end
	local button = Toy.Card(face, { Name = "Go", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, go), Size = UDim2.fromOffset(M.Go.W, M.Go.H), ZIndex = 6 }, "Dinheiro", press)
	UI.label({
		Name = "Word", AnchorPoint = MIDDLE, Position = UDim2.new(0.5, 0, 0.5, -3), Size = UDim2.new(1, -36, 0, 36), Text = Locale.T("BED_GO"), Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 4, ZIndex = 4,
		Parent = button,
	})
	K.Text(face, "Bye", Locale.T("BED_BYE"), 20, go + M.Go.H + 9, M.W - 40, M.Bye - 4, { TextXAlignment = CENTER, Font = UI.NumberFont, StrokeThickness = 2, TextColor3 = Color3.fromHex("#FFF4CF") })

	-- entra subindo um pouco, e as três do amanhã acendem em fila
	if not UI.lessMotion() then
		local at = face.Position
		face.Position = at + UDim2.fromOffset(0, 60)
		TweenService:Create(face, TweenInfo.new(M.In, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = at }):Play()
		UI.queue(rows, M.In * 0.6)
	end
	UISound.Play("UiOpen")
	PanelKit.Choose(button)
	local action = "AvenidaCloseBoaNoite"
	ContextActionService:BindActionAtPriority(action, function(_, state)
		if state == Enum.UserInputState.Begin then
			press()
		end
		return Enum.ContextActionResult.Sink
	end, false, Enum.ContextActionPriority.High.Value, Enum.KeyCode.Escape, Enum.KeyCode.ButtonB)
	local turned = gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(function() -- virou o celular
		face.Position = fit()
	end)
	return {
		Gui = gui,
		Drop = function()
			left = true
			turned:Disconnect()
			ContextActionService:UnbindAction(action)
			gui:Destroy()
		end,
	}
end

---------------------------------------------------------------------
-- O convite
---------------------------------------------------------------------

function BedtimeCard.Ask(opt: any, go: () -> ()): any
	local N = Book.Note
	local peek = Config.UI.Tomorrow.Peek
	local face, card = K.Open("Bedtime", N.W, peek + N.H, opt)
	K.Paper(face, peek, N.H - 40)
	BedtimeCard.Moon(face, UDim2.fromOffset(70, peek + 70), N.Moon, 7, -6)
	local x = 138
	Toy.Title(face, Locale.T("BED_ASK"), { Name = "Title", Position = UDim2.fromOffset(x, peek + 10), Size = UDim2.fromOffset(N.W - x - 40, 34), TextXAlignment = LEFT, StrokeThickness = 4, ZIndex = 7 })
	K.Text(face, "Say", Locale.T("BED_ASK_SAY"), x, peek + 45, N.W - x - 24, 52, { Font = UI.NumberFont, TextColor3 = GOLD, StrokeThickness = 2, TextWrapped = true })
	local button = Toy.Card(face, { Name = "Go", Position = UDim2.fromOffset(N.W - N.Go.W - 18, peek + N.H - N.Go.H - 14), Size = UDim2.fromOffset(N.Go.W, N.Go.H), ZIndex = 8 }, "Dinheiro", function()
		card.Leave()
		go()
	end)
	UI.label({
		Name = "Word", AnchorPoint = MIDDLE, Position = UDim2.new(0.5, 0, 0.5, -3), Size = UDim2.new(1, -20, 0, 32), Text = Locale.T("BED_ASK_GO"), Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 3.5,
		ZIndex = 4, Parent = button,
	})
	UISound.Play("UiOpen")
	return card
end

return BedtimeCard
