--[[
	TomorrowCard (ModuleScript em StarterPlayer > StarterPlayerScripts): os desenhos do AMANHÃ (Config.UI.Tomorrow). O cartão é o céu da noite, com as
	casas da avenida no pé; a lua de touca da mala do amanhã fica com a cabeça para fora, e cada prêmio mora numa janelinha redonda acesa. Só desenha:
	quando cada um aparece é do Tomorrow.
	  TomorrowCard.Note(linhas, opt) -> cartão        o bilhete do amanhã: as linhas do TomorrowRules.Lines, no máximo três
	  TomorrowCard.Case(mala, opt) -> cartão          ganhou a mala do amanhã: ela, o vulto e o nome do que tem dentro, e quando abre
	  TomorrowCard.Hello(dias, linha?, opt) -> cartão "VOCÊ VOLTOU!", o dia da pessoa na folhinha e, embaixo, o que espera por ela: linha(parent, y, altura)
	  TomorrowCard.Noel(parent, y, altura)            essa linha, com o presente do Ladrão Noel
	  TomorrowCard.Day(painel, dias)                  a folhinha com o dia, pendurada na faixa de um painel que já abriu
	  TomorrowCard.Strip(painel, linhas, em pé?) -> faixa   pendurada no pé do quadro de missões
	opt = { Free = a tela continua livre?, Stay = s na tela, Gone? = chamada quando ele sai (true = a pessoa fechou) }. cartão = { Gui, Leave() }. Ficam no canto da nota rápida
	(RateRules.Fit): fora do meio da tela, e do caminho dos dedos no celular. Um toque em qualquer parte do cartão o fecha.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local NatalScreenRules = require(Shared:WaitForChild("NatalScreenRules"))
local RateRules = require(Shared:WaitForChild("RateRules"))
local Rules = require(Shared:WaitForChild("TomorrowRules"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local MalaModel = require(script.Parent:WaitForChild("MalaModel"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local PrizeWords = require(script.Parent:WaitForChild("PrizeWords"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local TomorrowCard = {}

export type Options = { Free: () -> boolean, Stay: number, Gone: ((byHand: boolean) -> ())? }
export type Card = { Gui: ScreenGui, Leave: () -> () }
export type Drawer = (parent: Instance, y: number, tall: number) -> ()

local C = UI.Colors
local U = Config.UI.Tomorrow
TomorrowCard.Name = "AvenidaAmanha" -- (as cenas de filme escondem as telas "Avenida...", e a nota rápida e a oferta da loja esperam esta sair)
local NIGHT, DUSK, HOME, DOOR = Color3.fromHex("#3346AE"), Color3.fromHex("#86A0FF"), Color3.fromHex("#161D57"), Color3.fromHex("#2D3B96")
local RIM, GLOW = Color3.fromHex("#FFC634"), { Color3.fromHex("#FFF1B0"), Color3.fromHex("#FFC24A") }
local CREAM, GOLD, RED = Color3.fromHex("#FFF4CF"), Color3.fromHex("#FFD75E"), Color3.fromHex("#F0503C")
local SHADE = 0.86 -- quanto o vulto do achado é escuro
local LEFT, CENTER = Enum.TextXAlignment.Left, Enum.TextXAlignment.Center
local STARS = { { 0.44, 0.1, 5 }, { 0.6, 0.2, 4 }, { 0.72, 0.08, 6 }, { 0.84, 0.24, 4 }, { 0.95, 0.46, 5 }, { 0.03, 0.5, 5 } }
-- as casas no pé do céu: { a largura, a altura (partes do cartão e de U.Town), as janelas acesas }
local TOWN = { { 0.14, 0.52, 1 }, { 0.1, 0.94, 2 }, { 0.16, 0.4, 0 }, { 0.12, 0.78, 1 }, { 0.09, 1, 2 }, { 0.18, 0.5, 1 }, { 0.12, 0.84, 1 } }

---------------------------------------------------------------------
-- As peças
---------------------------------------------------------------------

local function text(parent: Instance, name: string, words: string, x: number, y: number, w: number, h: number, props: { [string]: any }?): TextLabel
	local all: { [string]: any } = props or {}
	all.Name, all.Text, all.Parent = name, words, parent
	all.Position, all.Size = UDim2.fromOffset(x, y), all.Size or UDim2.fromOffset(w, h)
	all.Font, all.TextColor3 = all.Font or UI.TitleFont, all.TextColor3 or C.White
	all.StrokeThickness, all.TextXAlignment, all.ZIndex = all.StrokeThickness or 3, all.TextXAlignment or LEFT, all.ZIndex or 6
	return UI.label(all)
end

local function plain(parent: Instance, name: string, position: UDim2, size: UDim2, color: Color3, fade: number, radius: number, z: number): Frame
	return UI.create("Frame", { Name = name, Position = position, Size = size, BackgroundColor3 = color, BackgroundTransparency = fade, BorderSizePixel = 0, Skin = false, ZIndex = z, Parent = parent }, { UI.corner(radius) })
end

-- o céu da noite, com umas estrelas paradas. `floor`: a que altura fica a rua, com as casas da avenida em pé nela, quase todas de luz apagada
local function paper(parent: Instance, top: number, floor: number?): Frame
	local sky = Toy.Card(parent, { Name = "Paper", Position = UDim2.fromOffset(0, top), Size = UDim2.new(1, 0, 1, -top), Radius = 18, Edge = 5, ZIndex = 2 }, NIGHT)
	for _, s in STARS do
		plain(sky, "Star", if floor then UDim2.new(s[1], 0, 0, s[2] * floor) else UDim2.fromScale(s[1], s[2]), UDim2.fromOffset(s[3], s[3]), CREAM, 0.25, 99, 1)
	end
	if not floor then
		return sky
	end
	local glow = plain(sky, "Dusk", UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0, floor), DUSK, 0, 14, 1) -- a claridade atrás das casas
	UI.create("UIGradient", { Rotation = 90, Transparency = NumberSequence.new(1, 0.35), Parent = glow })
	local street = plain(sky, "Street", UDim2.fromOffset(0, floor), UDim2.new(1, 0, 1, -floor - 5), HOME, 0, 14, 2)
	plain(street, "Edge", UDim2.fromOffset(0, 0), UDim2.new(1, 0, 0.5, 0), HOME, 0, 0, 2) -- o alto da rua é reto
	local at = 0.045
	for _, h in TOWN do
		local tall = math.floor(U.Town * h[2])
		local home = plain(sky, "Home", UDim2.new(at, 0, 0, floor - tall), UDim2.new(h[1] - 0.008, 0, 0, tall + 4), HOME, 0, 5, 2)
		for i = 1, h[3] do
			plain(home, "Lit", UDim2.new(0.5 * i - 0.28, 0, 0, 8 + 12 * (i % 2)), UDim2.fromOffset(8, 10), GLOW[2], 0.1, 2, 2)
		end
		at += h[1]
	end
	return sky
end

local function moon(parent: Instance, awake: boolean, x: number, y: number, size: number, tilt: number)
	MalaModel.Picture(parent, if awake then "LuaAcordada" else "LuaAmanha", {
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(size, size), Rotation = tilt, ZIndex = 7,
	}).Name = "Moon"
end

-- a janelinha acesa, com o prêmio dentro
local function window(parent: Instance, name: string, x: number, y: number, size: number): Frame
	local rim = UI.create("Frame", {
		Name = name, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(size, size), BackgroundColor3 = RIM, Skin = false, ZIndex = 5, Parent = parent,
	}, { UI.corner(99), UI.border(C.Ink, 3.5) })
	local glass = plain(rim, "Glass", UDim2.fromOffset(4, 4), UDim2.new(1, -8, 1, -8), C.White, 0, 99, 5)
	UI.create("UIGradient", { Rotation = 90, Color = ColorSequence.new(GLOW[1], GLOW[2]), Parent = glass })
	return rim
end

-- a barra onde o texto de cada prêmio fica, saindo de trás da janelinha: escura no céu, azul na rua (`lit`)
local function slot(parent: Instance, name: string, x: number, y: number, w: number, h: number, lit: boolean?)
	plain(parent, name, UDim2.fromOffset(x, y - h / 2), UDim2.fromOffset(w, h), if lit then DOOR else C.Ink, if lit then 0 else 0.5, 13, 4)
end

local function sticker(frame: Frame, image: string, grow: number)
	PanelKit.Sticker(frame, "Icon", image, UDim2.fromScale(0.5, 0.5), frame.Size.X.Offset * grow, 6)
end

local function model(frame: Frame, name: string, grow: number, shape: number?)
	local size = frame.Size.X.Offset * grow
	MalaModel.Picture(frame, name, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(size, size), ZIndex = 6 }, shape)
end

-- a folhinha do calendário: o dia da pessoa
local function sheet(parent: Instance, days: number, center: UDim2, size: number, tilt: number, z: number)
	local leaf = UI.create("Frame", {
		Name = "Days", AnchorPoint = Vector2.new(0.5, 0.5), Position = center, Size = UDim2.fromOffset(size, size * 1.08), Rotation = tilt, BackgroundColor3 = C.White, Skin = false, ZIndex = z, Parent = parent,
	}, { UI.corner(14), UI.border(C.Ink, 4) })
	local band = size * 0.42
	UI.create("Frame", { Name = "Band", Size = UDim2.new(1, 0, 0, band), BackgroundColor3 = RED, BorderSizePixel = 0, Skin = false, ZIndex = z + 1, Parent = leaf }, { UI.corner(14) })
	UI.create("Frame", { Name = "Edge", Position = UDim2.fromOffset(0, band - 14), Size = UDim2.new(1, 0, 0, 14), BackgroundColor3 = RED, BorderSizePixel = 0, Skin = false, ZIndex = z + 1, Parent = leaf }) -- o pé da faixa é reto
	for i = 0, 1 do -- as argolas, uma de cada lado da palavra
		UI.create("Frame", {
			Name = "Ring", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.18 + 0.64 * i, 0, 0, 1), Size = UDim2.fromOffset(size * 0.1, size * 0.24), BackgroundColor3 = C.White, Skin = false, ZIndex = z + 3, Parent = leaf,
		}, { UI.corner(99), UI.border(C.Ink, 3) })
	end
	local word = UI.upper(Locale.T("BACK_DAY"))
	text(leaf, "Word", word, size * 0.06, band * 0.22, size * 0.88, band * 0.76, { TextXAlignment = CENTER, StrokeThickness = 2.5, ZIndex = z + 2 })
	text(leaf, "Number", tostring(days), size * 0.06, band + size * 0.01, size * 0.88, size * 0.62, { TextXAlignment = CENTER, TextColor3 = C.Ink, StrokeThickness = 0, ZIndex = z + 2 })
end

---------------------------------------------------------------------
-- O cartão que entra pelo lado
---------------------------------------------------------------------

local function open(name: string, w: number, h: number, opt: Options): (Frame, Card)
	local x, y, out, k = RateRules.Fit(Hud.Screen(), w, h)
	local gui = UI.create("ScreenGui", {
		Name = TomorrowCard.Name, ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = Config.UI.Panel.DisplayOrder - 1, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = Players.LocalPlayer:WaitForChild("PlayerGui"),
	})
	local frame = UI.create("TextButton", {
		Name = name, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w * k, h * k), BackgroundTransparency = 1, Text = "", AutoButtonColor = false, Selectable = false, Skin = false, Parent = gui, -- no controle, não rouba a seleção
	})
	UI.autoScale(frame)
	local small = UI.create("UIScale", { Scale = k })
	local face = UI.create("Frame", { Name = "Face", Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1, Parent = frame }, { small })
	local leaving, over = false, os.clock() + opt.Stay

	local function leave(byHand: boolean?)
		if leaving then
			return
		end
		leaving = true
		ScreenTurn.Left(TomorrowCard.Name)
		if opt.Gone then
			opt.Gone(byHand == true)
		end
		if UI.lessMotion() then
			gui:Destroy()
			return
		end
		local away = TweenService:Create(frame, TweenInfo.new(U.Out, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { Position = UDim2.fromOffset(out, y) })
		away.Completed:Once(function()
			gui:Destroy()
		end)
		away:Play()
	end
	frame.Activated:Connect(function()
		if not leaving then
			UISound.Play("UiClose")
			leave(true)
		end
	end)
	-- o X diz que dá para fechar; o dedo pega no cartão inteiro
	local cross = Toy.Card(face, { Name = "Cross", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(1, -7, 0, U.Peek + 7), Size = UDim2.fromOffset(U.Cross, U.Cross), Radius = 12, ZIndex = 9 }, "Perigo")
	for i = 0, 3 do -- as duas pernas: primeiro o contorno das duas, depois o branco
		local fat = if i < 2 then 13 else 6
		UI.create("Frame", {
			Name = "Leg", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, 0, 0.5, -2), Size = UDim2.fromOffset(U.Cross * 0.5 + fat - 6, fat), Rotation = if i % 2 == 0 then 45 else -45, BackgroundColor3 = if i < 2 then C.Ink else C.White,
			BorderSizePixel = 0, Skin = false, ZIndex = 2 + i, Parent = cross,
		}, { UI.corner(4) })
	end
	if not UI.lessMotion() then
		frame.Position = UDim2.fromOffset(out, y)
		TweenService:Create(frame, TweenInfo.new(U.In, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Position = UDim2.fromOffset(x, y) }):Play()
	end
	task.spawn(function()
		while not leaving do
			task.wait(Config.Tomorrow.Note.Tick)
			if leaving or not gui.Parent then
				return
			elseif os.clock() >= over or not opt.Free() then
				leave()
				return
			end
			local nx, ny, no, nk = RateRules.Fit(Hud.Screen(), w, h) -- virou o celular: vai para o lugar novo
			if nx ~= x or ny ~= y then
				x, y, out, small.Scale = nx, ny, no, nk
				frame.Position, frame.Size = UDim2.fromOffset(x, y), UDim2.fromOffset(w * nk, h * nk)
			end
		end
	end)
	return face, { Gui = gui, Leave = leave }
end

---------------------------------------------------------------------
-- O que cada linha diz
---------------------------------------------------------------------

local function when(at: number, short: boolean?): string -- short = na faixa, que já diz AMANHÃ no começo: só a hora
	local now = Workspace:GetServerTimeNow()
	local moment = math.floor(at)
	local offset = (DateTime.fromUnixTimestamp(moment) :: any):ToLocalTime()
	local utc = (DateTime.fromUnixTimestamp(moment) :: any):ToUniversalTime()
	local shift = (offset.Hour - utc.Hour) * 3600 + (offset.Minute - utc.Minute) * 60 -- o fuso de quem está jogando
	if offset.Day ~= utc.Day then
		shift += if DateTime.fromUniversalTime(offset.Year, offset.Month, offset.Day).UnixTimestamp > DateTime.fromUniversalTime(utc.Year, utc.Month, utc.Day).UnixTimestamp then 86400 else -86400
	end
	local w = Rules.When(at, now, shift, Locale.Language())
	return if short and w.Key == "TOMORROW_NEXT" then w.Time else Locale.T(w.Key, { time = w.Time })
end

-- { título, o resto, a figura na janelinha }
local function tell(line: Rules.Line): (string, string, (Frame) -> ())
	if line.Id == "Gift" then
		local gift = line.Gift :: Rules.Gift
		local items = NatalScreenRules.Items(gift.Items)
		return Locale.T("TOMORROW_GIFT_" .. gift.Kind), PrizeWords.Line(items), function(frame)
			sticker(frame, if gift.Kind == "Natal" then "presente" else items[1] and items[1].Icon or "presente", 0.86)
		end
	elseif line.Id == "Mala" then
		return Locale.T("MALA_NAME_" .. line.Mala.Kind), Locale.T("TOMORROW_OPENS", { when = when(line.At :: number) }), function(frame)
			model(frame, "Mala" .. line.Mala.Kind, 1.06)
		end
	elseif line.Id == "Night" then
		return Locale.T("TOMORROW_NIGHT", { money = PrizeWords.Money(math.floor(line.Money :: number)) }), Locale.T("TOMORROW_NIGHT_SAY"), function(frame)
			sticker(frame, "cofre", 0.82)
		end
	end
	return Locale.T("TOMORROW_TURN"), when(line.At :: number), function(frame)
		sticker(frame, "celular", 0.82)
	end
end

---------------------------------------------------------------------
-- Os cartões
---------------------------------------------------------------------

function TomorrowCard.Note(lines: { Rules.Line }, opt: Options): Card
	local N = U.Note
	local frame, card = open("Note", N.W, U.Peek + N.Head + #lines * N.Row + N.Foot, opt)
	paper(frame, U.Peek, N.Head - 2)
	moon(frame, false, 54, U.Peek + 20, N.Moon, -8)
	Toy.Title(frame, UI.upper(Locale.T("TOMORROW_TITLE")), { Name = "Title", Position = UDim2.fromOffset(106, U.Peek + 9), Size = UDim2.fromOffset(N.W - 106 - 44, N.Head - 14), TextXAlignment = LEFT, StrokeThickness = 4.5, ZIndex = 6 })
	for i, line in lines do
		local y = U.Peek + N.Head + (i - 0.5) * N.Row
		local title, more, draw = tell(line)
		slot(frame, line.Id .. "Slot", N.Pad + N.Eye / 2, y, N.W - 2 * N.Pad - N.Eye / 2, N.Slot, true)
		draw(window(frame, line.Id, N.Pad + N.Eye / 2, y, N.Eye))
		local x = N.Pad + N.Eye + 11
		text(frame, line.Id .. "Text", title, x, if more == "" then y - 15 else y - 27, N.W - x - 22, 29)
		text(frame, line.Id .. "More", more, x, y + 1, N.W - x - 22, 25, { Font = UI.NumberFont, TextColor3 = GOLD, StrokeThickness = 0 })
	end
	UISound.Play("UiOpen")
	return card
end

function TomorrowCard.Case(mala: any, opt: Options): Card
	local K = U.Case
	local frame, card = open("Case", K.W, U.Peek + K.H, opt)
	paper(frame, U.Peek)
	Toy.Title(frame, UI.upper(Locale.T("MALA_NAME_" .. mala.Kind)), { Name = "Title", Position = UDim2.fromOffset(20, U.Peek + 11), Size = UDim2.fromOffset(K.W - 20 - 44, 42), TextXAlignment = LEFT, StrokeThickness = 4.5, ZIndex = 6 })
	-- a mala num clarão, embaixo do nome
	local middle = U.Peek + 62 + K.Eye / 2
	plain(frame, "Halo", UDim2.fromOffset(K.Left / 2 + 6 - K.Halo / 2, middle - K.Halo / 2 + 2), UDim2.fromOffset(K.Halo, K.Halo), DUSK, 0.25, 99, 4)
	MalaModel.Picture(frame, "Mala" .. mala.Kind, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(K.Left / 2 + 6, middle + 6), Size = UDim2.fromOffset(K.Picture, K.Picture), Rotation = -4, ZIndex = 6 })
	local x = K.Left + 6
	-- o que tem dentro: o vulto e o nome
	local eye = window(frame, "Find", x + K.Eye / 2, middle, K.Eye)
	if mala.Find then
		model(eye, "Achado" .. mala.Find, 0.84, SHADE)
	else
		sticker(eye, "malote", 0.86) -- já tem os oito achados: vem mais dinheiro
	end
	local name = if mala.Find then Locale.T("ACHADO_" .. mala.Find) else Locale.T("MALA_FIND_MORE", { n = math.floor(Config.Malas.Twice * 100 + 0.5) })
	slot(frame, "FindSlot", x + K.Eye / 2, middle, K.W - x - K.Eye / 2 - 16, K.Eye - 4)
	local from = x + K.Eye + 9
	text(frame, "FindName", name, from, middle - 28, K.W - from - 22, 56, { TextWrapped = true })
	-- quando abre: a placa dourada pendurada no pé
	local bar = Toy.Card(frame, { Name = "When", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, 10), Size = UDim2.new(1, -36, 0, K.Bar), ZIndex = 7 }, "Lendario")
	text(bar, "WhenText", UI.upper(Locale.T("TOMORROW_OPENS", { when = when(mala.Ready) })), 16, (K.Bar - 34) / 2 - 2, K.W - 68, 34, { TextXAlignment = CENTER, StrokeThickness = 3.5, ZIndex = 3 })
	UISound.Play("LevelUp")
	return card
end

function TomorrowCard.Hello(days: number, line: Drawer?, opt: Options): Card
	local H = U.Hello
	local more = if line then H.Line + 12 else 0
	local frame, card = open("Hello", H.W, U.Peek + H.H + more, opt)
	paper(frame, U.Peek, H.H - 14)
	moon(frame, true, 60, U.Peek + 40, H.Moon, 6)
	Toy.Title(frame, UI.upper(Locale.T("BACK_TITLE")), { Name = "Title", Position = UDim2.fromOffset(114, U.Peek + 7), Size = UDim2.fromOffset(H.W - 114 - 126, H.H - 18), TextWrapped = true, StrokeThickness = 4.5, ZIndex = 6 })
	sheet(frame, days, UDim2.fromOffset(H.W - 68, U.Peek + H.H / 2 - 1), H.Leaf, 5, 6)
	if line then
		local host = UI.create("Frame", { Name = "Line", Position = UDim2.fromOffset(14, U.Peek + H.H), Size = UDim2.new(1, -28, 0, H.Line), BackgroundTransparency = 1, ZIndex = 5, Parent = frame })
		line(host, 0, H.Line)
	end
	UISound.Play("LevelUp")
	return card
end

function TomorrowCard.Noel(parent: Instance, y: number, tall: number)
	local plate = Toy.Card(parent, { Name = "NoelNote", Position = UDim2.fromOffset(0, y), Size = UDim2.new(1, 0, 0, tall), ZIndex = 4 }, "Perigo")
	Toy.Rays(plate, 0.18)
	PanelKit.Sticker(plate, "Icon", "noel", UDim2.new(0, tall * 0.8, 0.5, -2), tall * 1.3, 6, -6)
	text(plate, "NoelText", Locale.T("BACK_NOEL"), tall * 1.5, 5, 0, 0, { Size = UDim2.new(1, -tall * 1.5 - 14, 1, -14), TextWrapped = true })
end

function TomorrowCard.Day(panel: Instance, days: number)
	sheet(panel, days, UDim2.new(1, -U.Day.X, 0, U.Day.Y), U.Day.Size, 6, 9)
end

---------------------------------------------------------------------
-- A faixa no pé do quadro de missões: só a figura e o número de cada uma
---------------------------------------------------------------------

local function brief(line: Rules.Line): string -- (o prêmio inteiro está escrito no bilhete)
	if line.Id == "Gift" then
		return PrizeWords.Line({ NatalScreenRules.Items((line.Gift :: Rules.Gift).Items)[1] })
	elseif line.Id == "Night" then
		return Locale.T("TOMORROW_UP_TO", { money = PrizeWords.Money(math.floor(line.Money :: number)) })
	end
	return when(line.At :: number, true)
end

function TomorrowCard.Strip(panel: GuiObject, lines: { Rules.Line }, tall: boolean?): Frame
	local S = U.Strip
	local w, h = panel.Size.X.Offset - 2 * S.Side, if tall then S.HTall else S.H
	local bar = UI.create("Frame", { Name = "Tomorrow", Position = UDim2.new(0, S.Side, 1, -S.Over), Size = UDim2.fromOffset(w, h), BackgroundTransparency = 1, ZIndex = 9, Parent = panel })
	paper(bar, 0)
	local head = if tall then w * 0.42 else S.Head
	moon(bar, false, if tall then head / 2 else 44, if tall then h * 0.36 else h / 2 - 3, if tall then 92 else 74, -8)
	Toy.Title(bar, UI.upper(Locale.T("TOMORROW_TITLE")), {
		Name = "Title", Position = UDim2.fromOffset(if tall then 14 else 86, if tall then h - 50 else (h - 42) / 2), Size = UDim2.fromOffset(if tall then head - 22 else head - 92, 38), StrokeThickness = 4.5, ZIndex = 6,
		TextXAlignment = if tall then CENTER else LEFT,
	})
	local count = #lines
	for i, line in lines do
		local _, _, draw = tell(line)
		local size = if tall then 38 else 46
		local step = if tall then (h - 16) / count else (w - head - 14) / count
		local x, y = if tall then head + size / 2 + 6 else head + (i - 1) * step + size / 2 + 2, if tall then 8 + (i - 0.5) * step else h / 2 - 2
		local from, letters = x + size / 2 + 8, if tall then 30 else 27
		local room = if tall then w - from - 22 else step - size - 20
		slot(bar, line.Id .. "Slot", x, y, from + room + 8 - x, size - 8)
		draw(window(bar, line.Id, x, y, size))
		text(bar, line.Id .. "Text", brief(line), from, y - letters / 2, room, letters)
	end
	return bar
end

-- as peças destes cartões, para o do boa noite (BedtimeCard) sair igual
TomorrowCard.Kit = { Text = text, Plain = plain, Paper = paper, Window = window, Slot = slot, Sticker = sticker, Model = model, When = when, Tell = tell, Open = open }

return TomorrowCard
