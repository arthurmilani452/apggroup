--[[
	RaceScreen (ModuleScript em StarterPlayer > StarterPlayerScripts): a CORRIDA DO CAMBURÃO na tela de cada um. Só desenha: quem decide é o servidor
	(Game/Race), e toda conta sai do relógio dele (RaceRules.Show), sem nada de rede por segundo. Nunca mais de um aviso grande por vez.
	  • No último minuto, o cartão do canto: CORRIDA EM 0:45 e o CORRER (R no teclado, Y no controle). Quem já tem lugar lê VOCÊ VAI CORRER! e tem um X
	    para desistir. Nos 10 segundos finais o número pula e faz um tique baixinho. Não aparece na lição, com malote, com polícia atrás ou numa cena
	  • Na largada, no meio: 3, 2, 1, JÁ!, cada um estourando com o apito. Quem é rápido lê quanto dá de vantagem e VOCÊ SAI EM 8, até o 3, 2, 1 dele.
	    A arrancada (Espaço, A no controle, ou o botão no lugar do de atacar) só existe nessa hora
	  • Correndo: o próprio tempo no alto e, embaixo, a barra que enche até o tempo a bater. Nos 15 segundos finais do limite, vermelho e para trás
	  • Chegou: o número para no tempo que o servidor marcou e vai para a placa do resultado (a medalha, o lugar, o dinheiro e, se for, o recorde
	    na tarja); some sozinha
	O cartão e a placa têm o quadriculado da bandeirada no fundo.
	Enquanto a pessoa corre, o resto da tela some (Config.UI.Race.Hide), e volta por qualquer motivo que a corrida dela acabe.
	As cenas são do RaceScene: ele põe em RaceScreen.After[aviso] o que tem de vir depois da parte daqui (na largada, a câmera já virada para a rua).
	  RaceScreen.Start(onBottom)  - monta e liga tudo; onBottom(px) = até onde o cronômetro desce (os avisos do alto ficam embaixo dele)
	  RaceScreen.Step(now)        - um passo (o quadro chama; a conferência também)
	  RaceScreen.Now()            - a hora do servidor (a conferência troca)
]]

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Config = require(Shared:WaitForChild("Config"))
local HudLayout = require(Shared:WaitForChild("HudLayout"))
local Locale = require(Shared:WaitForChild("Locale"))
local RaceRules = require(Shared:WaitForChild("RaceRules"))
local Bits = require(script.Parent:WaitForChild("PanelBits"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local PrizeWords = require(script.Parent:WaitForChild("PrizeWords"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RaceScreen = {}

RaceScreen.After = {} :: { [string]: (any) -> () } -- por nome do aviso do servidor (RaceStart, RaceFinish, RacePodium)

local R = Config.UI.Race
local W, K, D = R.Watch, R.Count, R.Dash
local C = UI.Colors
local CENTER = Vector2.new(0.5, 0.5)
local DASH = "CorridaArrancada" -- o nome da ação nas teclas
local AIM = Vector3.new(13, 5, 0) -- a câmera atrás de quem larga (ele olha para -X, para a praça)
local PLACES: { string | Color3 } = { "Lendario", "Comum", Color3.fromHex("#D98A4E") } -- a placa do resultado na cor da medalha: ouro, prata e bronze
local PASSED = Color3.fromHex(Config.UI.Kit.Tones.Comum[1]) -- a barra quando o tempo a bater já passou

local player = Players.LocalPlayer

type Card = { Frame: Frame, Back: any, Caption: TextLabel, Number: TextLabel, Join: TextButton, Leave: TextButton, Signed: boolean? }
type Watch = {
	Frame: Frame, Row: Frame, Digits: (string, Color3) -> (), Text: TextLabel, Line: TextLabel, Extra: TextLabel, Tag: Frame, -- Tag: a tarja do recorde (o texto dela é o Extra)
	Goal: Frame, Level: (number, Color3?, number?) -> (), Mark: number, -- a barra do tempo a bater e até onde ela já foi pintada
	Board: any, Medal: ImageLabel, Purse: Frame, Money: TextLabel, Shown: Result?, -- a placa do resultado e o que está nela agora
}
type Count = { Box: Frame, Star: ImageLabel, Number: TextLabel, Above: TextLabel, Line: TextLabel }
type Word = { Text: string, Color: Color3, Until: number }
type Result = { Digits: string?, Text: string?, Tone: string | Color3, Medal: string, Line: string, Money: string, Extra: string?, Until: number }

local gui: ScreenGui? = nil
local card: Card, watch: Watch, count: Count, dash: TextButton
local remote: RemoteEvent? = nil
local onBottom: (number) -> () = function(_: number) end
local bottom = 0

local me = { Speed = 0, Wait = 0, Best = 0 } -- o que o servidor contou na largada
local word: Word? = nil -- o resultado da arrancada
local result: Result? = nil -- o resultado da corrida
local beat: string? = nil -- o que está no meio da tela agora
local lockUntil = 0
local pushed, freed = false, false
local bound = false -- as teclas da arrancada estão presas
local hidden: { [ScreenGui]: boolean } = {}
local curtained = false -- o resto da tela está guardado (e as armas também)
local ranAt = -math.huge -- a última hora em que ele estava correndo
local cornerOff = false

function RaceScreen.Now(): number
	return Workspace:GetServerTimeNow()
end

---------------------------------------------------------------------
-- As peças
---------------------------------------------------------------------

local function newScreen(name: string, order: number): ScreenGui
	return UI.create("ScreenGui", {
		Name = name, ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = order, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui"),
	})
end

local function ask(what: string, value: any?)
	if remote then
		remote:FireServer(what, value)
	end
end

local function join()
	if not card.Frame.Visible or card.Signed or os.clock() < lockUntil then
		return
	end
	lockUntil = os.clock() + R.Lock
	ask("Join")
end

-- o quadriculado da bandeirada, no tom do próprio cartão: forte na ponta do desenho e sumindo para o outro lado
local function checkers(host: GuiObject, side: number, rows: number, columns: number)
	for row = 0, rows - 1 do
		for column = row % 2, columns - 1, 2 do
			UI.create("Frame", {
				Name = "Check", Position = UDim2.fromOffset(4 + column * side, 4 + row * side), Size = UDim2.fromOffset(side, side), BackgroundColor3 = C.Ink, BackgroundTransparency = 0.7 + 0.3 * column / columns,
				BorderSizePixel = 0, Skin = false, ZIndex = 1, Parent = host,
			})
		end
	end
end

local function letters(parent: Instance, name: string, x: number, y: number, w: number, h: number, color: Color3, stroke: number): TextLabel
	return UI.label({
		Name = name, Position = UDim2.fromOffset(x, y), Size = UDim2.fromOffset(w, h), Text = "", Font = UI.TitleFont, TextColor3 = color, StrokeThickness = stroke, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 5, Parent = parent,
	})
end

local function buildCard(screen: ScreenGui)
	local frame = UI.create("Frame", { Name = "Card", AnchorPoint = CENTER, Size = UDim2.fromOffset(R.W, R.H), BackgroundTransparency = 1, Visible = false, Parent = screen })
	local back = Toy.Card(frame, { Name = "Back", Size = UDim2.fromScale(1, 1), ZIndex = 1 }, "Lendario")
	checkers(back, 19, 4, 14)
	-- o tênis já vai saindo do cartão
	Toy.Image(frame, "Icon", if AssetIds.corrida then "corrida" else "tenis", {
		AnchorPoint = CENTER, Position = UDim2.new(0, R.Icon * 0.46 - R.Nose, 0.5, -3), Size = UDim2.fromOffset(R.Icon, R.Icon), Rotation = -8, ScaleType = Enum.ScaleType.Fit, ZIndex = 4,
	})
	local left = math.floor(R.Icon * 0.95) - R.Nose
	local caption = letters(frame, "Caption", left, 8, 100, 24, C.White, 3)
	local number = letters(frame, "Number", left, 32, 112, 44, C.White, 4)
	local go = UI.button({
		Name = "Join", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -9, 0.5, -2), Size = UDim2.fromOffset(R.Go[1], R.Go[2]), BackgroundColor3 = C.Buy, ZIndex = 4, Parent = frame,
	}, Locale.T("RACE_JOIN"), join)
	if UserInputService.KeyboardEnabled and not UserInputService.TouchEnabled then
		local key = Toy.Card(go, { Name = "Key", AnchorPoint = CENTER, Position = UDim2.new(1, -4, 0, 1), Size = UDim2.fromOffset(28, 28), Radius = 8, Edge = 3, ZIndex = 6 }, "Noite")
		UI.label({ Name = "Text", AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, 0.46), Size = UDim2.fromOffset(24, 21), Text = R.Keys[1], Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 0, ZIndex = 7, Parent = key })
	end
	local leave = UI.cross({ Name = "Leave", AnchorPoint = CENTER, Position = UDim2.new(1, -32, 0.5, -2), Size = UDim2.fromOffset(R.Clear, R.Clear), ZIndex = 5, Parent = frame }, function()
		if card.Signed and os.clock() >= lockUntil then
			lockUntil = os.clock() + R.Lock
			ask("Leave")
		end
	end)
	card = { Frame = frame, Back = back, Caption = caption, Number = number, Join = go, Leave = leave, Signed = nil }
end

-- o número em casas de largura fixa: correndo, um algarismo não empurra o outro
local function digits(parent: Instance): (Frame, (string, Color3) -> ())
	local row = UI.create("Frame", { Name = "Digits", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), Size = UDim2.fromOffset(0, W.H), BackgroundTransparency = 1, ZIndex = 5, Parent = parent })
	local cells: { TextLabel } = {}
	local shown, tint = "", C.White
	return row, function(text: string, color: Color3)
		if text ~= shown then
			local x = 0
			for i = 1, math.max(#text, #cells) do
				local char = string.sub(text, i, i)
				local cell = cells[i]
				if not cell then
					cell = UI.label({ Name = "Cell" .. i, AnchorPoint = Vector2.new(0.5, 0), Size = UDim2.fromOffset(W.H * 1.2, W.H), Text = "", Font = UI.TitleFont, TextColor3 = tint, StrokeThickness = 5, Parent = row })
					cells[i] = cell
				end
				local wide = if char == "" then 0 elseif string.match(char, "%d") then W.Digit else W.Dot
				if cell.Text ~= char then
					cell.Text = char
				end
				cell.Position = UDim2.fromOffset(x + wide / 2, 0)
				x += wide
			end
			row.Size = UDim2.fromOffset(x, W.H)
			shown = text
		end
		if color ~= tint then
			tint = color
			for _, cell in cells do
				cell.TextColor3 = color
			end
		end
	end
end

local function buildWatch(screen: ScreenGui)
	local B = W.Board
	local frame = UI.create("Frame", { Name = "Watch", AnchorPoint = Vector2.new(0.5, 0), Size = UDim2.fromOffset(640, B.Y + B.H), BackgroundTransparency = 1, Visible = false, Parent = screen })
	UI.autoScale(frame)
	local row, paint = digits(frame)
	-- correndo: embaixo do número, a barra que enche até o tempo a bater
	local tube, level = Toy.Tube(frame, { Name = "Goal", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, W.H + 1), Size = UDim2.fromOffset(W.Goal[1], W.Goal[2]), Visible = false, ZIndex = 1 }, C.Buy)
	-- chegou: a placa, com a medalha saindo pela ponta
	local x = 320 - B.W / 2
	local board = Toy.Card(frame, { Name = "Board", Position = UDim2.fromOffset(x, B.Y), Size = UDim2.fromOffset(B.W, B.H), Visible = false, ZIndex = 1 }, "Lendario")
	checkers(board, 25, 4, 16)
	local medal = Toy.Image(board, "Medal", "corrida", { AnchorPoint = CENTER, Position = UDim2.new(0, B.Medal * 0.34, 0.5, 2), Size = UDim2.fromOffset(B.Medal, B.Medal), Rotation = -8, ScaleType = Enum.ScaleType.Fit, ZIndex = 4 })
	local purse = UI.create("Frame", { Name = "Purse", AnchorPoint = Vector2.new(0, 0.5), BackgroundColor3 = C.Ink, BackgroundTransparency = 0.5, BorderSizePixel = 0, Skin = false, ZIndex = 4, Parent = frame }, { UI.corner(12) })
	PanelKit.Sticker(purse, "Icon", "malote", UDim2.new(0, 24, 0.5, 0), 48, 5, -8)
	-- a tarja do recorde, na quina de cima
	local tag = Toy.Card(frame, { Name = "Tag", AnchorPoint = CENTER, Position = UDim2.fromOffset(x + B.W - B.Tag[1] / 2 + 8, B.Y + 25), Size = UDim2.fromOffset(B.Tag[1], B.Tag[2]), Rotation = 4, Radius = 12, ZIndex = 6 }, C.Ink)
	local extra = letters(tag, "Extra", 10, 4, B.Tag[1] - 20, B.Tag[2] - 12, C.Action, 0)
	extra.TextXAlignment = Enum.TextXAlignment.Center
	watch = {
		Frame = frame, Row = row, Digits = paint, Text = letters(frame, "Text", x + B.Left, B.Y + 12, B.W - B.Left - 20, 42, C.White, 5), Line = letters(frame, "Line", 0, 0, 640, W.Line, C.White, 3),
		Extra = extra, Tag = tag, Goal = tube, Level = level, Mark = -1, Board = board, Medal = medal, Purse = purse, Money = letters(purse, "Value", 46, 6, 100, 30, C.Gain, 3.5), Shown = nil,
	}
end

local function buildCount(screen: ScreenGui)
	local box = UI.create("Frame", { Name = "Count", AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, K.Y), Size = UDim2.fromOffset(640, K.Size), BackgroundTransparency = 1, Visible = false, Parent = screen })
	UI.autoScale(box)
	local star = Toy.Image(box, "Burst", "kit_estouro", {
		AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(K.Size * 3, K.Size * 1.7), ScaleType = Enum.ScaleType.Fit, ImageTransparency = 1, ZIndex = 0,
	})
	UI.create("UIScale", { Name = "Grow", Parent = star })
	local number = UI.label({ Name = "Number", AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(640, K.Size), Text = "", Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 9, ZIndex = 2, Parent = box })
	local above = UI.label({ Name = "Above", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 0.5, -K.Out / 2 - 8), Size = UDim2.fromOffset(640, K.Line * 1.3), Text = "", Font = UI.TitleFont, TextColor3 = C.White, StrokeThickness = 4, ZIndex = 2, Parent = box })
	local line = UI.label({ Name = "Line", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 1, 2), Size = UDim2.fromOffset(640, K.Line), Text = "", Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3.5, ZIndex = 2, Parent = box })
	count = { Box = box, Star = star, Number = number, Above = above, Line = line }
end

---------------------------------------------------------------------
-- A arrancada
---------------------------------------------------------------------

-- dá para tocar agora? De Early segundos antes da vez dele até o fim da janela
local function pushable(now: number): boolean
	local go = tonumber(player:GetAttribute("RaceGo"))
	return player:GetAttribute("Racing") == true and go ~= nil and now >= go - D.Early and now <= go + Config.Race.Dash.Late
end

local function push()
	local now = RaceScreen.Now()
	if pushed or not pushable(now) then
		return
	end
	pushed = true -- uma chance só: a mesma regra do servidor
	ask("Dash", now)
	UI.pulse(dash, 0.2)
end

local function buildDash(screen: ScreenGui)
	local button, text = UI.bare({ Name = "Dash", AnchorPoint = CENTER, Size = UDim2.fromOffset(D.Size, D.Size), Visible = false, Parent = screen }, Locale.T("RACE_DASH"), push)
	button:SetAttribute("PressSound", "") -- quem faz barulho é o resultado
	local area = button:FindFirstChild("TouchArea")
	for _, target in { button :: GuiObject, if area and area:IsA("GuiObject") then area else nil } do
		target.InputBegan:Connect(function(input) -- vale o encostar do dedo, não o soltar: a janela é curta
			if input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then
				push()
			end
		end)
	end
	local function layer(name: string, image: string, size: number, z: number, tint: Color3?): ImageLabel
		return Toy.Image(button, name, image, {
			AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(size, size), ZIndex = z, ImageColor3 = if tint then Skin.Tint(tint) else C.White,
		})
	end
	layer("Case", "toy_botao", 1.1, 1)
	layer("Dome", "toy_miolo", 1.36, 2, C.Green)
	local icon = layer("Icon", "tenis", D.Icon, 3)
	icon.ScaleType, icon.Rotation = Enum.ScaleType.Fit, -8
	text.AnchorPoint, text.Position, text.Size, text.ZIndex = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, 6), UDim2.new(1, 26, 0, D.NameH), 4;
	(text:FindFirstChildOfClass("UIStroke") :: UIStroke).Thickness = 3
	dash = button
end

-- as teclas só são desta tela enquanto a janela está aberta: depois do JÁ! o Espaço volta a ser o pulo
local function bind(on: boolean)
	if on == bound then
		return
	end
	bound = on
	if not on then
		ContextActionService:UnbindAction(DASH)
		return
	end
	local keys = {}
	for i, name in D.Keys do
		keys[i] = (Enum.KeyCode :: any)[name]
	end
	ContextActionService:BindActionAtPriority(DASH, function(_, state: Enum.UserInputState)
		if state == Enum.UserInputState.Begin then
			push()
		end
		return Enum.ContextActionResult.Sink
	end, false, Enum.ContextActionPriority.High.Value, table.unpack(keys))
end

---------------------------------------------------------------------
-- O que muda na tela
---------------------------------------------------------------------

local function sized(object: GuiObject, at: HudLayout.Rect, own: number)
	object.Position = UDim2.fromOffset(at.X + at.W / 2, at.Y + at.H / 2)
	UI.autoScale(object, at.W / (own * UI.currentScale()))
end

local function topOf(racing: boolean): number
	local screen = Hud.Screen()
	-- acabou: os botões do jogo voltaram, e com o celular em pé eles ficam no alto
	return if not racing and screen.H > screen.W then Hud.CenterTop() else HudLayout.RaceWatch(screen)
end

local function place()
	local screen = Hud.Screen()
	sized(card.Frame, HudLayout.Race(screen), R.W)
	sized(dash, HudLayout.Attack(screen), D.Size)
end

local function say(label: TextLabel, text: string, color: Color3?)
	if label.Text ~= text then
		label.Text = text
	end
	if color and label.TextColor3 ~= color then
		label.TextColor3 = color
	end
end

-- o convite pode aparecer? (o servidor confere de novo na hora de entrar e na largada)
local function free(): boolean
	local character = player.Character
	if not character or Cutscenes.Busy() then
		return false
	end
	return player:GetAttribute("RaceIn") ~= nil
		or (tonumber(player:GetAttribute("Tutorial")) or 0) > Config.Tutorial.Steps
			and player:GetAttribute("Chased") ~= true
			and character:GetAttribute("Knocked") ~= true
			and (tonumber(character:GetAttribute("Carrying")) or 0) <= 0
end

-- no celular o cartão usa a ponta da faixa de cima: o relógio do canto sai enquanto ele está ali (no meio de uma cena, só volta quando ela acaba)
local function corner(off: boolean)
	if off == cornerOff or not off and Cutscenes.Busy() then
		return
	end
	local clock = (player:WaitForChild("PlayerGui") :: any):FindFirstChild("AvenidaClock")
	cornerOff = off
	if clock and UserInputService.TouchEnabled and not hidden[clock] then
		clock.Enabled = not off
	end
end

local function paintCard(shown: RaceRules.Shown)
	local left = shown.Card
	corner(left ~= nil)
	if not left then
		card.Frame.Visible, card.Signed = false, nil
		return
	end
	local new = not card.Frame.Visible
	if new or card.Signed ~= shown.Signed then
		local signed = shown.Signed
		local was = card.Signed
		card.Signed = signed
		Skin.Tone(card.Back, if signed then "Dinheiro" else "Lendario")
		card.Join.Visible, card.Leave.Visible = not signed, signed
		card.Caption.Text = Locale.T(if signed then "RACE_SIGNED" else "RACE_IN")
		card.Caption.Size = UDim2.fromOffset(R.W - card.Caption.Position.X.Offset - (if signed then R.Clear + 16 else R.Go[1] + 13), 24)
		if signed and was == false then
			lockUntil = os.clock() + R.Lock
			FX.Sound("UiEquip")
			UI.pulse(card.Frame, 0.08)
		end
	end
	if new then
		card.Frame.Visible = true
		place()
		UI.popIn(card.Frame)
		FX.Sound("Whistle", nil, 0.3)
	end
	local text = RaceRules.Clock(left)
	if card.Number.Text ~= text then
		card.Number.Text = text
		if shown.Tick then
			UI.pulse(card.Number, 0.22)
			FX.Sound("UiPress", nil, 0.35, 1.2)
		end
	end
end

-- um número novo no meio da tela: ele estoura e o brilho atrás dele abre e some
local function burst(n: number)
	local last = n == 0
	count.Number.Size = UDim2.fromOffset(640, if last then K.Go else K.Size)
	say(count.Number, if last then Locale.T("RACE_GO") else tostring(n), if last then C.Gain else C.White)
	FX.Sound("Whistle", nil, if last then 0.8 else 0.5, if last then 1.3 else 1)
	UI.pulse(count.Number, K.Pop)
	if UI.lessMotion() then
		return
	end
	local star, grow = count.Star, count.Star:FindFirstChild("Grow") :: UIScale
	star.ImageTransparency, star.Rotation, grow.Scale = 0.1, 6 - n * 14, 0.35
	local info = TweenInfo.new(if last then 0.5 else 0.38, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	TweenService:Create(grow, info, { Scale = if last then 1.25 else 1 }):Play()
	TweenService:Create(star, info, { ImageTransparency = 1 }):Play()
end

local function hint(): string
	if UserInputService.TouchEnabled then
		return Locale.T("RACE_HINT_TOUCH")
	end
	return Locale.T(if UserInputService:GetLastInputType().Name:match("^Gamepad") then "RACE_HINT_PAD" else "RACE_HINT_KEY")
end

local function paintCount(shown: RaceRules.Shown, now: number, go: number?)
	local kind, n = shown.Big, shown.Number
	if kind == "count" and n == 0 and go and now - go > K.Gone then
		kind = nil -- o JÁ! já foi
	end
	local own = if kind then `{kind}{n}` else nil
	if own ~= beat then
		beat = own
		if kind == "count" then
			burst(n :: number)
		elseif kind == "out" then
			count.Number.Size = UDim2.fromOffset(640, K.Out)
			say(count.Number, tostring(n), C.Action)
			say(count.Above, Locale.T("RACE_OUT"))
		end
	end
	local said = word
	if said and now >= said.Until then
		word, said = nil, nil
	end
	count.Box.Visible = kind ~= nil or said ~= nil
	count.Number.Visible = kind ~= nil
	count.Above.Visible = kind == "out"
	local edge = RaceRules.Edge(me.Wait)
	if said then
		say(count.Line, said.Text, said.Color)
	elseif kind == "out" and edge then
		say(count.Line, Locale.T("RACE_EDGE", { time = edge }), C.White)
	elseif kind == "count" and n ~= 0 and not pushed then
		say(count.Line, hint(), C.Action)
	else
		say(count.Line, "")
	end
	count.Line.Position = UDim2.new(0.5, 0, 0.5, (if kind == "out" then K.Out / 2 + 10 else K.Size / 2 + 4))
end

-- o tempo a bater: o recorde de hoje; sem ele, o melhor da própria pessoa
local function goal(): (string, number)
	local lang = Locale.Language()
	local record = tonumber(Workspace:GetAttribute("RaceRecord"))
	if record then
		return `{Locale.T("RACE_RECORD")} {RaceRules.Watch(record, lang)}`, record
	end
	return if me.Best > 0 then `{Locale.T("RACE_MINE")} {RaceRules.Watch(me.Best, lang)}` else "", me.Best
end

-- a placa do resultado (done) ou a barra do tempo a bater (nil): cada peça no lugar dela
local function arrange(done: Result?)
	local B = W.Board
	local left = 320 - B.W / 2 + B.Left
	watch.Shown = done
	watch.Goal.Visible = false
	watch.Board.Visible, watch.Purse.Visible, watch.Tag.Visible = done ~= nil, done ~= nil and done.Money ~= "", done ~= nil and done.Extra ~= nil
	watch.Row.AnchorPoint = Vector2.new(if done then 0 else 0.5, 0)
	watch.Row.Position = if done then UDim2.fromOffset(left, B.Y + 48) else UDim2.fromScale(0.5, 0)
	local line = watch.Line
	line.TextXAlignment = if done then Enum.TextXAlignment.Left else Enum.TextXAlignment.Center
	line.Position = if done then UDim2.fromOffset(left, B.Y + 11) else UDim2.fromOffset(0, W.H + W.Goal[2] + 6)
	line.Size = if done then UDim2.fromOffset(B.W - B.Left - 20, 36) else UDim2.fromOffset(640, W.Line)
	if not done then
		return
	end
	watch.Digits(done.Digits or "", C.White)
	watch.Text.Text, watch.Line.Text, watch.Extra.Text, watch.Money.Text = done.Text or "", done.Line, done.Extra or "", done.Money
	Skin.Tone(watch.Board, done.Tone)
	watch.Medal.Image = AssetIds[done.Medal]
	local x = if done.Digits then watch.Row.Size.X.Offset + 14 else 0
	local wide = math.min(Bits.Wide(done.Money, 30) + 6, B.W - B.Left - x - 68)
	watch.Money.Size = UDim2.fromOffset(wide, 30)
	watch.Purse.Size, watch.Purse.Position = UDim2.fromOffset(wide + 56, 42), UDim2.fromOffset(left + x, B.Y + 48 + W.H / 2)
end

local function paintWatch(shown: RaceRules.Shown, now: number, racing: boolean)
	local done = result
	if done and (now >= done.Until or shown.Watch ~= nil) then
		result, done = nil, nil
	end
	local time = shown.Watch
	watch.Frame.Visible = time ~= nil or done ~= nil
	if watch.Shown ~= done then
		arrange(done)
	end
	local tall = W.H + 8
	if time then
		local last = shown.Last
		watch.Digits(if last then RaceRules.Clock(last) else RaceRules.Watch(time, Locale.Language()), if last then C.Danger else C.White)
		local line, best = goal()
		say(watch.Text, "")
		say(watch.Line, line)
		say(watch.Extra, "")
		watch.Goal.Visible = line ~= ""
		if line ~= "" then
			tall += W.Goal[2] + W.Line
			local mark = math.floor(math.min(1, time / best) * W.Goal[1] / 2) * 2 / W.Goal[1] -- de dois em dois pontos: não mexe na tela a cada quadro
			if mark ~= watch.Mark then
				watch.Mark = mark
				watch.Level(mark, if mark == 1 then PASSED else C.Buy)
			end
		end
	elseif done then
		tall = W.Board.Y + W.Board.H + 8
	end
	local down = 0
	if watch.Frame.Visible then
		local top = topOf(racing)
		watch.Frame.Position = UDim2.new(0.5, 0, 0, top)
		down = top + tall * UI.currentScale()
	end
	if math.abs(down - bottom) > 0.5 then
		bottom = down
		onBottom(down)
	end
end

-- só o cronômetro na frente de quem corre. O que já estava escondido (a rota, dentro de casa) não é daqui: quem escondeu devolve
local function curtain(on: boolean)
	if on then
		local all = player:WaitForChild("PlayerGui")
		for _, name in R.Hide do
			local screen = all:FindFirstChild(name)
			if screen and screen:IsA("ScreenGui") and screen.Enabled then
				screen.Enabled = false
				hidden[screen] = true
			end
		end
		curtained = true
		if player:GetAttribute("HandsBusy") ~= true then
			player:SetAttribute("HandsBusy", true) -- as armas (e as teclas delas) ficam guardadas
		end
	elseif curtained and not Cutscenes.Busy() then
		curtained = false
		for screen in hidden do
			screen.Enabled = true
		end
		table.clear(hidden)
		player:SetAttribute("HandsBusy", nil)
	end
end

function RaceScreen.Step(now: number)
	if not gui then
		return
	end
	local racing = player:GetAttribute("Racing") == true
	local go = if racing then tonumber(player:GetAttribute("RaceGo")) else nil
	local shown = RaceRules.Show(now, {
		In = tonumber(player:GetAttribute("RaceIn")), At = if racing then tonumber(Workspace:GetAttribute("RaceAt")) else nil, Go = go, Free = free(),
	})
	if not racing then
		pushed, freed, word = false, false, nil
	elseif go and now >= go and not freed and me.Speed > 0 then
		freed = true
		local _, _, humanoid = SceneKit.Body()
		if humanoid and humanoid.WalkSpeed <= 0 then
			humanoid.WalkSpeed = me.Speed -- na hora exata do JÁ!; a ordem do servidor, que é a que vale, chega um instante depois
		end
	end
	paintCard(shown)
	if racing then
		ranAt = now
	end
	curtain(racing or now - ranAt < R.Back) -- depois do cartão: ele devolve o relógio do canto, e quem larga já o guarda
	paintCount(shown, now, go)
	paintWatch(shown, now, racing)
	local open = pushable(now)
	dash.Visible = open and UserInputService.TouchEnabled
	bind(open and not pushed)
end

---------------------------------------------------------------------
-- O que o servidor conta
---------------------------------------------------------------------

-- a câmera atrás dele, olhando para onde se corre (a de antes podia estar virada para qualquer lado)
local function face()
	local _, root = SceneKit.Body()
	local camera = Workspace.CurrentCamera
	if root and camera and camera.CameraType == Enum.CameraType.Custom then
		local head = root.Position + Vector3.new(0, 1.5, 0)
		camera.CFrame = CFrame.lookAt(head + AIM, head)
	end
end

-- o resultado em cima das faixas pretas de uma cena (on), ou no lugar de sempre
function RaceScreen.Lift(on: boolean)
	if gui then
		gui.DisplayOrder = if on then Config.Cutscenes.DisplayOrder + 1 else R.Order
	end
end

local heard: { [string]: (any) -> () } = {}

function heard.RaceStart(data: any)
	me = { Speed = 0, Wait = 0, Best = tonumber(data.Best) or 0 }
	for _, runner in data.List do
		if runner.Id == player.UserId then
			me.Speed, me.Wait = runner.Speed, runner.Go - RaceRules.Go(data.Start)
		end
	end
	pushed, freed, word, result = false, false, nil, nil
	PanelKit.CloseCurrent()
	for _, name in { "CodeGame", "DanceWheel" } do -- as duas telas cheias que não são janelas do PanelKit: abertas, a contagem ficaria atrás
		pcall(function()
			(require(script.Parent:FindFirstChild(name)) :: any).Close() -- (sem esperar por ele: a largada não pode parar aqui)
		end)
	end
	face()
end

function heard.RaceDash(data: any)
	local hit = data.Result == "hit"
	word = {
		Text = Locale.T(if hit then "RACE_DASH_HIT" elseif data.Result == "early" then "RACE_DASH_EARLY" else "RACE_DASH_LATE"),
		Color = if hit then C.Gain else C.Danger, Until = RaceScreen.Now() + K.Word,
	}
	UI.pulse(count.Line, 0.3)
	if hit then
		FX.Sound("Boing", nil, 0.7, 1.15)
		Juice.Punch(8, 0.16)
	else
		FX.Sound("UiDeny", nil, 0.6)
	end
end

local function money(n: any): string
	local paid = tonumber(n) or 0
	return if paid > 0 then "+" .. PrizeWords.Money(math.floor(paid)) else ""
end

function heard.RaceFinish(data: any)
	local rank, paid = Locale.T("RACE_PLACE", { place = data.Place }), money(data.Money)
	local step = tonumber(data.Place) or 0 -- o degrau do pódio
	result = {
		Digits = RaceRules.Watch(data.Time, Locale.Language()), Tone = PLACES[step] or "Raro", Medal = if PLACES[step] and AssetIds["medalha_" .. step] then "medalha_" .. step else "corrida", Line = rank, Money = paid,
		Extra = if data.Record then Locale.T("RACE_NEW_RECORD") elseif data.Beat then Locale.T("RACE_NEW_BEST") else nil, Until = RaceScreen.Now() + W.Hold,
	}
	UI.pulse(watch.Frame, 0.25)
	FX.Sound(if data.Record or data.Beat then "LevelUp" else "Tchaching")
end

function heard.RaceOut(data: any)
	if data.Why == "time" then
		result = { Text = Locale.T("RACE_TIME_UP"), Tone = "Perigo", Medal = "corrida", Line = "", Money = money(data.Money), Until = RaceScreen.Now() + W.Hold }
		UI.pulse(watch.Frame, 0.2)
	end
end

function RaceScreen.Start(bottomChanged: ((number) -> ())?)
	if gui then
		return
	end
	onBottom = bottomChanged or onBottom
	local screen = newScreen("AvenidaRace", R.Order)
	buildCard(screen)
	buildWatch(screen)
	arrange(nil)
	buildDash(screen)
	buildCount(newScreen("AvenidaRaceCount", K.Order))
	gui = screen
	place()
	screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(place)

	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	remote = remotes:WaitForChild("Race") :: RemoteEvent
	remotes:WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
		if type(data) ~= "table" then
			return
		end
		local fn, after = heard[kind], RaceScreen.After[kind]
		if fn then
			fn(data)
		end
		if after then
			task.spawn(after, data) -- uma cena que falha não leva a tela junto
		end
	end)
	UserInputService.InputBegan:Connect(function(input, taken)
		if not taken and table.find(R.Keys, input.KeyCode.Name) then
			join()
		end
	end)
	local warned = false
	RunService.Heartbeat:Connect(function()
		local ok, err = pcall(RaceScreen.Step, RaceScreen.Now())
		if not ok and not warned then
			warned = true
			warn("[RaceScreen]", err)
		end
	end)
end

return RaceScreen
