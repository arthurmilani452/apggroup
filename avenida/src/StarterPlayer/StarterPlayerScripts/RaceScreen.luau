--[[
	RaceScreen (ModuleScript em StarterPlayer > StarterPlayerScripts): a CORRIDA DO CAMBURÃO na tela de cada um. Só desenha: quem decide é o servidor
	(Game/Race), e toda conta sai do relógio dele (RaceRules.Show), sem nada de rede por segundo. Nunca mais de um aviso grande por vez.
	  • No último minuto, o cartão do canto: CORRIDA EM 0:45 e o CORRER (R no teclado, Y no controle). Quem já tem lugar lê VOCÊ VAI CORRER! e tem um X
	    para desistir. Nos 10 segundos finais o número pula e faz um tique baixinho. Não aparece na lição, com malote, com polícia atrás ou numa cena
	  • Na largada, no meio: 3, 2, 1, JÁ!, cada um estourando com o apito. Quem é rápido lê quanto dá de vantagem e VOCÊ SAI EM 8, até o 3, 2, 1 dele.
	    A arrancada (Espaço, A no controle, ou o botão no lugar do de atacar) só existe nessa hora
	  • Correndo: o próprio tempo no alto e, embaixo, pequeno, o tempo a bater. Nos 15 segundos finais do limite, vermelho e para trás
	  • Chegou: o número para no tempo que o servidor marcou e vira o resultado (o lugar, o dinheiro e, se for, o recorde); some sozinho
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
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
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

local player = Players.LocalPlayer

type Card = { Frame: Frame, Rim: (Color3) -> (), Caption: TextLabel, Number: TextLabel, Join: TextButton, Leave: TextButton, Signed: boolean? }
type Watch = { Frame: Frame, Digits: (string, Color3) -> (), Text: TextLabel, Line: TextLabel, Extra: TextLabel }
type Count = { Box: Frame, Star: ImageLabel, Number: TextLabel, Above: TextLabel, Line: TextLabel }
type Word = { Text: string, Color: Color3, Until: number }
type Result = { Digits: string?, Text: string?, Color: Color3, Line: string, Extra: string?, Until: number }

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

local function buildCard(screen: ScreenGui)
	local frame = UI.create("Frame", { Name = "Card", AnchorPoint = CENTER, Size = UDim2.fromOffset(R.W, R.H), Visible = false, Parent = screen })
	local rim = Toy.Plate(frame, C.Action)
	-- o tênis pula para fora da placa
	Toy.Image(frame, "Icon", if AssetIds.corrida then "corrida" else "tenis", {
		AnchorPoint = CENTER, Position = UDim2.new(0, R.Icon * 0.42, 0.5, -4), Size = UDim2.fromOffset(R.Icon, R.Icon), Rotation = -8, ScaleType = Enum.ScaleType.Fit, ZIndex = 4,
	})
	local left = math.floor(R.Icon * 0.92)
	local caption = UI.label({
		Name = "Caption", Position = UDim2.fromOffset(left, 9), Size = UDim2.new(1, -left - R.Clear, 0, 23), Text = "", Font = UI.TitleFont, TextColor3 = C.Ink, StrokeThickness = 0,
		TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 3, Parent = frame,
	})
	local number = UI.label({
		Name = "Number", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromOffset(left, 54), Size = UDim2.fromOffset(112, 44), Text = "", Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3.5,
		TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 3, Parent = frame,
	})
	local go = UI.button({
		Name = "Join", AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -11, 0.5, -1), Size = UDim2.fromOffset(R.Go[1], R.Go[2]), BackgroundColor3 = C.Green, ZIndex = 4, Parent = frame,
	}, Locale.T("RACE_JOIN"), join)
	if UserInputService.KeyboardEnabled and not UserInputService.TouchEnabled then
		UI.label({ Name = "Key", AnchorPoint = CENTER, Position = UDim2.new(1, -4, 0, 3), Size = UDim2.fromOffset(26, 26), Text = R.Keys[1], Font = UI.TitleFont, TextColor3 = C.Action, StrokeThickness = 3.5, ZIndex = 6, Parent = go })
	end
	local leave = UI.bare({
		Name = "Leave", AnchorPoint = CENTER, Position = UDim2.new(1, -28, 0.5, -1), Size = UDim2.fromOffset(R.Clear, R.Clear), ZIndex = 5, Parent = frame,
	}, "", function()
		if card.Signed and os.clock() >= lockUntil then
			lockUntil = os.clock() + R.Lock
			ask("Leave")
		end
	end)
	Toy.Image(leave, "Cross", "toy_xis", { AnchorPoint = CENTER, Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(1.05, 1.05), ScaleType = Enum.ScaleType.Fit, ZIndex = 5 })
	card = { Frame = frame, Rim = rim, Caption = caption, Number = number, Join = go, Leave = leave, Signed = nil }
end

-- o número em casas de largura fixa: correndo, um algarismo não empurra o outro
local function digits(parent: Instance): (string, Color3) -> ()
	local row = UI.create("Frame", { Name = "Digits", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), Size = UDim2.fromOffset(0, W.H), BackgroundTransparency = 1, Parent = parent })
	local cells: { TextLabel } = {}
	local shown, tint = "", C.White
	return function(text: string, color: Color3)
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
	local frame = UI.create("Frame", { Name = "Watch", AnchorPoint = Vector2.new(0.5, 0), Size = UDim2.fromOffset(640, W.H + 2 * W.Line + 4), BackgroundTransparency = 1, Visible = false, Parent = screen })
	UI.autoScale(frame)
	local function text(name: string, y: number, h: number, color: Color3): TextLabel
		return UI.label({ Name = name, AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, y), Size = UDim2.new(1, 0, 0, h), Text = "", Font = UI.TitleFont, TextColor3 = color, StrokeThickness = 3, Parent = frame })
	end
	watch = {
		Frame = frame, Digits = digits(frame), Text = text("Text", 0, W.H, C.White), Line = text("Line", W.H, W.Line, C.White), Extra = text("Extra", W.H + W.Line + 2, W.Line, C.Gain),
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
		card.Rim(if signed then C.Gain else C.Action)
		card.Join.Visible, card.Leave.Visible = not signed, signed
		card.Caption.Text = Locale.T(if signed then "RACE_SIGNED" else "RACE_IN")
		card.Caption.Size = UDim2.fromOffset(if signed then R.W - R.Icon - R.Clear - 6 else R.W - R.Icon - R.Go[1] - 16, 23)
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
local function goal(): string
	local lang = Locale.Language()
	local record = tonumber(Workspace:GetAttribute("RaceRecord"))
	if record then
		return `{Locale.T("RACE_RECORD")} {RaceRules.Watch(record, lang)}`
	end
	return if me.Best > 0 then `{Locale.T("RACE_MINE")} {RaceRules.Watch(me.Best, lang)}` else ""
end

local function paintWatch(shown: RaceRules.Shown, now: number, racing: boolean)
	local done = result
	if done and (now >= done.Until or shown.Watch ~= nil) then
		result, done = nil, nil
	end
	local time = shown.Watch
	watch.Frame.Visible = time ~= nil or done ~= nil
	local lines = 0
	if time then
		local last = shown.Last
		watch.Digits(if last then RaceRules.Clock(last) else RaceRules.Watch(time, Locale.Language()), if last then C.Danger else C.White)
		local line = goal()
		say(watch.Text, "")
		say(watch.Line, line, C.White)
		say(watch.Extra, "")
		lines = if line == "" then 0 else 1
	elseif done then
		watch.Digits(done.Digits or "", done.Color)
		say(watch.Text, done.Text or "", done.Color)
		say(watch.Line, done.Line, C.White)
		say(watch.Extra, done.Extra or "")
		lines = if done.Extra then 2 elseif done.Line == "" then 0 else 1
	end
	local down = 0
	if watch.Frame.Visible then
		local top = topOf(racing)
		watch.Frame.Position = UDim2.new(0.5, 0, 0, top)
		down = top + (W.H + lines * (W.Line + 2) + 4) * UI.currentScale()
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
	return if (tonumber(n) or 0) > 0 then "+$" .. SceneKit.Money(n) else ""
end

function heard.RaceFinish(data: any)
	local rank, paid = Locale.T("RACE_PLACE", { place = data.Place }), money(data.Money)
	result = {
		Digits = RaceRules.Watch(data.Time, Locale.Language()), Color = C.Action, Line = if paid == "" then rank else `{rank}   {paid}`,
		Extra = if data.Record then Locale.T("RACE_NEW_RECORD") elseif data.Beat then Locale.T("RACE_NEW_BEST") else nil, Until = RaceScreen.Now() + W.Hold,
	}
	UI.pulse(watch.Frame, 0.25)
	FX.Sound(if data.Record or data.Beat then "LevelUp" else "Tchaching")
end

function heard.RaceOut(data: any)
	if data.Why == "time" then
		result = { Text = Locale.T("RACE_TIME_UP"), Color = C.Danger, Line = money(data.Money), Until = RaceScreen.Now() + W.Hold }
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
